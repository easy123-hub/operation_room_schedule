from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import OperatingRoom, RoomLeaderBinding
from nurse.models import Nurse


def operating_room_list(request):
    """手术间列表页面"""
    rooms = OperatingRoom.objects.all()
    leaders = Nurse.objects.filter(role='leader', is_active=True)
    return render(request, 'operating_room/room_list.html', {
        'rooms': rooms,
        'leaders': leaders,
    })


@require_http_methods(["POST"])
def operating_room_create(request):
    """创建手术间"""
    room_number = request.POST.get('room_number')
    name = request.POST.get('name')
    room_type = request.POST.get('room_type', 'general')

    if OperatingRoom.objects.filter(room_number=room_number).exists():
        messages.error(request, f'手术间编号 {room_number} 已存在！')
        return redirect('operating_room_list')

    OperatingRoom.objects.create(
        room_number=room_number,
        name=name,
        room_type=room_type,
    )
    messages.success(request, f'手术间 {name} 创建成功！')
    return redirect('operating_room_list')


@require_http_methods(["POST"])
def operating_room_edit(request, pk):
    """编辑手术间"""
    room = get_object_or_404(OperatingRoom, pk=pk)
    room.room_number = request.POST.get('room_number')
    room.name = request.POST.get('name')
    room.room_type = request.POST.get('room_type', 'general')
    room.save()
    messages.success(request, f'手术间 {room.name} 更新成功！')
    rooms = OperatingRoom.objects.all()
    leaders = Nurse.objects.filter(role='leader', is_active=True)
    return render(request, 'operating_room/room_list.html', {
        'rooms': rooms,
        'leaders': leaders,
    })


@require_http_methods(["POST"])
def operating_room_delete(request, pk):
    """删除手术间"""
    room = get_object_or_404(OperatingRoom, pk=pk)
    room_name = room.name
    room.delete()
    messages.success(request, f'手术间 {room_name} 已删除！')
    return redirect('operating_room_list')


@require_http_methods(["POST"])
def bind_leader(request):
    """绑定组长到手术间"""
    room_id = request.POST.get('room_id')
    leader_id = request.POST.get('leader_id')

    room = get_object_or_404(OperatingRoom, pk=room_id)
    leader = get_object_or_404(Nurse, pk=leader_id)

    # 检查是否已存在绑定关系
    binding = RoomLeaderBinding.objects.filter(room=room, is_active=True).first()
    if binding:
        binding.leader = leader
        binding.save()
        messages.success(request, f'手术间 {room.room_number} 组长已更新为 {leader.name}！')
    else:
        RoomLeaderBinding.objects.create(room=room, leader=leader, is_active=True)
        messages.success(request, f'组长 {leader.name} 已绑定到手术间 {room.room_number}！')

    rooms = OperatingRoom.objects.all()
    leaders = Nurse.objects.filter(role='leader', is_active=True)
    return render(request, 'operating_room/room_list.html', {
        'rooms': rooms,
        'leaders': leaders,
    })


@require_http_methods(["POST"])
def unbind_leader(request, pk):
    """解绑组长"""
    binding = get_object_or_404(RoomLeaderBinding, pk=pk)
    room_number = binding.room.room_number
    leader_name = binding.leader.name
    binding.delete()
    messages.success(request, f'手术间 {room_number} 的组长 {leader_name} 已解绑！')
    return redirect('operating_room_list')


def quick_create_rooms(request):
    """快速创建31个手术间"""
    created = []
    for i in range(1, 32):
        room_number = f"OR{i:02d}"
        if not OperatingRoom.objects.filter(room_number=room_number).exists():
            OperatingRoom.objects.create(
                room_number=room_number,
                name=f"手术间 {i:02d}",
                room_type='general'
            )
            created.append(room_number)

    if created:
        messages.success(request, f'成功创建 {len(created)} 个手术间！')
    else:
        messages.info(request, '所有手术间已存在，无需创建！')

    return redirect('operating_room_list')


def get_rooms_api(request):
    """获取手术间列表API"""
    rooms = OperatingRoom.objects.filter(is_active=True)
    data = [{
        'id': r.id,
        'room_number': r.room_number,
        'name': r.name,
        'room_type': r.room_type,
        'leader': r.leader_bindings.filter(is_active=True).first().leader.name if r.leader_bindings.filter(is_active=True).first() else None
    } for r in rooms]
    return JsonResponse(data, safe=False)
