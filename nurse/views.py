from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import Nurse, NurseGroup


def nurse_list(request):
    """护士列表页面"""
    nurses = Nurse.objects.select_related('group').all()
    groups = NurseGroup.objects.all()
    return render(request, 'nurse/nurse_list.html', {
        'nurses': nurses,
        'groups': groups,
    })


def nurse_group_list(request):
    """护士分组列表页面"""
    groups = NurseGroup.objects.all()
    return render(request, 'nurse/group_list.html', {'groups': groups})


@require_http_methods(["POST"])
def nurse_create(request):
    """创建护士"""
    name = request.POST.get('name')
    employee_id = request.POST.get('employee_id')
    phone = request.POST.get('phone')
    email = request.POST.get('email')
    group_id = request.POST.get('group')
    role = request.POST.get('role', 'member')

    if Nurse.objects.filter(employee_id=employee_id).exists():
        messages.error(request, f'工号 {employee_id} 已存在！')
        return redirect('nurse_list')

    group = NurseGroup.objects.get(id=group_id) if group_id else None

    Nurse.objects.create(
        name=name,
        employee_id=employee_id,
        phone=phone,
        email=email,
        group=group,
        role=role,
    )
    messages.success(request, f'护士 {name} 创建成功！')
    return redirect('nurse_list')


@require_http_methods(["POST"])
def nurse_edit(request, pk):
    """编辑护士"""
    nurse = get_object_or_404(Nurse, pk=pk)
    nurse.name = request.POST.get('name')
    nurse.employee_id = request.POST.get('employee_id')
    nurse.phone = request.POST.get('phone')
    nurse.email = request.POST.get('email')
    group_id = request.POST.get('group')
    nurse.role = request.POST.get('role', 'member')

    if group_id:
        nurse.group = NurseGroup.objects.get(id=group_id)
    else:
        nurse.group = None

    nurse.save()
    messages.success(request, f'护士 {nurse.name} 更新成功！')
    nurses = Nurse.objects.select_related('group').all()
    groups = NurseGroup.objects.all()
    return render(request, 'nurse/nurse_list.html', {
        'nurses': nurses,
        'groups': groups,
    })


@require_http_methods(["POST"])
def nurse_delete(request, pk):
    """删除护士"""
    nurse = get_object_or_404(Nurse, pk=pk)
    nurse_name = nurse.name
    nurse.delete()
    messages.success(request, f'护士 {nurse_name} 已删除！')
    return redirect('nurse_list')


@require_http_methods(["POST"])
def nurse_group_create(request):
    """创建护士分组"""
    name = request.POST.get('name')
    if NurseGroup.objects.filter(name=name).exists():
        messages.error(request, f'分组 {name} 已存在！')
    else:
        NurseGroup.objects.create(name=name)
        messages.success(request, f'分组 {name} 创建成功！')
    return redirect('nurse_group_list')


@require_http_methods(["POST"])
def nurse_group_delete(request, pk):
    """删除护士分组"""
    group = get_object_or_404(NurseGroup, pk=pk)
    group_name = group.name
    group.delete()
    messages.success(request, f'分组 {group_name} 已删除！')
    return redirect('nurse_group_list')


def get_nurses_by_group(request):
    """获取指定分组的护士列表（API）"""
    group_id = request.GET.get('group_id')
    if group_id:
        nurses = Nurse.objects.filter(group_id=group_id, is_active=True)
    else:
        nurses = Nurse.objects.filter(is_active=True)

    data = [{'id': n.id, 'name': n.name, 'role': n.role} for n in nurses]
    return JsonResponse(data, safe=False)


def get_all_active_nurses(request):
    """获取所有在职护士列表（API）"""
    nurses = Nurse.objects.filter(is_active=True).select_related('group')
    data = [{
        'id': n.id,
        'name': n.name,
        'employee_id': n.employee_id,
        'group': n.group.name if n.group else '',
        'role': n.role,
        'role_display': n.get_role_display()
    } for n in nurses]
    return JsonResponse(data, safe=False)
