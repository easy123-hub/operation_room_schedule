from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Q
from datetime import datetime, timedelta

from .models import WeeklySchedule, DailySchedule, DailyScheduleDetail, ShiftType, SchedulingRule
from nurse.models import Nurse, NurseGroup
from operating_room.models import OperatingRoom, RoomLeaderBinding


def get_week_start_date(date_str=None):
    """获取指定日期所在周的周一"""
    if date_str:
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
    else:
        date = timezone.now().date()

    # 周一是weekday=1，周日是weekday=7
    weekday = date.weekday()  # 0=周一, 6=周日
    week_start = date - timedelta(days=weekday)
    return week_start


def home(request):
    """整合首页 - 显示所有功能模块和统计数据"""
    today = timezone.now().date()
    week_start = get_week_start_date(today.strftime('%Y-%m-%d'))
    weekday_today = today.weekday() + 1  # 1-7
    weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    weekday_today_name = weekday_names[today.weekday()]

    # 统计数据
    nurse_count = Nurse.objects.filter(is_active=True).count()
    leader_count = Nurse.objects.filter(role='leader', is_active=True).count()
    group_count = NurseGroup.objects.count()
    room_count = OperatingRoom.objects.filter(is_active=True).count()
    bound_room_count = RoomLeaderBinding.objects.filter(is_active=True).count()

    # 今日排班数据
    today_daily = DailySchedule.objects.filter(schedule_date=today).first()
    today_details = today_daily.details.count() if today_daily else 0

    # 今日已发布日排班的一览表（只显示已安排护士的手术间）
    published_daily_schedule = None
    assigned_rooms = []
    if today_daily and today_daily.is_published:
        # 获取已安排护士的手术间
        details = today_daily.details.select_related(
            'room', 'scrub_nurse', 'scrub_nurse2', 'circulating_nurse', 'circulating_nurse2'
        ).filter(
            Q(scrub_nurse__isnull=False) |
            Q(scrub_nurse2__isnull=False) |
            Q(circulating_nurse__isnull=False) |
            Q(circulating_nurse2__isnull=False)
        )
        for detail in details:
            assigned_rooms.append({
                'room_number': detail.room.room_number,
                'room_name': detail.room.name,
                'scrub_nurse': detail.scrub_nurse.name if detail.scrub_nurse else None,
                'scrub_nurse2': detail.scrub_nurse2.name if detail.scrub_nurse2 else None,
                'circulating_nurse': detail.circulating_nurse.name if detail.circulating_nurse else None,
                'circulating_nurse2': detail.circulating_nurse2.name if detail.circulating_nurse2 else None,
            })
        published_daily_schedule = today_daily

    # 本周排班统计
    week_schedules = WeeklySchedule.objects.filter(week_start_date=week_start)
    day_shift_count = week_schedules.filter(shift='day', weekday=weekday_today).count()
    night_shift_count = week_schedules.filter(shift='night', weekday=weekday_today).count()
    off_count = week_schedules.filter(shift='off', weekday=weekday_today).count()

    # 最近一周的日排班
    recent_dailies = DailySchedule.objects.order_by('-schedule_date')[:7]

    # 格式化周开始日期为字符串（用于模板链接）
    week_start_str = week_start.strftime('%Y-%m-%d')

    context = {
        'today': today,
        'week_start': week_start,
        'week_start_str': week_start_str,
        'weekday_today': weekday_today,
        'weekday_today_name': weekday_today_name,
        'nurse_count': nurse_count,
        'leader_count': leader_count,
        'group_count': group_count,
        'room_count': room_count,
        'bound_room_count': bound_room_count,
        'today_daily': today_daily,
        'today_details': today_details,
        'published_daily_schedule': published_daily_schedule,
        'assigned_rooms': assigned_rooms,
        'day_shift_count': day_shift_count,
        'night_shift_count': night_shift_count,
        'off_count': off_count,
        'recent_dailies': recent_dailies,
    }
    return render(request, 'schedule/home.html', context)


def schedule_index(request):
    """排班管理首页"""
    return redirect('home')


def weekly_schedule_list(request):
    """周排班列表"""
    # 获取当前周或指定的周
    week_start_str = request.GET.get('week_start')
    if week_start_str:
        week_start = datetime.strptime(week_start_str, '%Y-%m-%d').date()
    else:
        week_start = get_week_start_date()

    # 获取该周每天的排班数据
    nurses = Nurse.objects.filter(is_active=True).select_related('group')

    # 获取所有排班数据
    all_schedules = WeeklySchedule.objects.filter(
        week_start_date=week_start
    ).select_related('nurse', 'nurse__group')

    # 构建护士排班数据：{nurse_id: [day1_shift, day2_shift, ...]}
    nurse_schedules = {}
    for s in all_schedules:
        nurse_id = s.nurse_id  # 使用外键ID
        if nurse_id not in nurse_schedules:
            nurse_schedules[nurse_id] = ['', '', '', '', '', '', '']
        nurse_schedules[nurse_id][s.weekday - 1] = s.shift

    # 构建护士排班行数据
    nurse_rows = []
    for nurse in nurses:
        shifts = nurse_schedules.get(nurse.id, ['', '', '', '', '', '', ''])
        nurse_rows.append({
            'nurse': nurse,
            'shifts': shifts
        })

    # 计算上一周和下一周
    prev_week = week_start - timedelta(days=7)
    next_week = week_start + timedelta(days=7)
    week_end = week_start + timedelta(days=6)

    weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']

    # 构建本周日期列表（用于模板显示）
    week_dates = []
    today = timezone.now().date()
    for day_idx in range(7):
        day_date = week_start + timedelta(days=day_idx)
        week_dates.append({
            'date': day_date,
            'day': day_date.day,
            'weekday': day_date.weekday(),
            'weekday_short': weekday_names[day_idx],
            'is_today': day_date == today
        })

    # 获取当前周的起始日期
    current_week_start = get_week_start_date()

    # 获取所有护士分组
    nurse_groups = NurseGroup.objects.all()

    # 构建本周每天的上班人员预览
    week_preview = []
    for day_idx in range(7):
        day_date = week_start + timedelta(days=day_idx)
        weekday_num = day_idx + 1  # 1-7

        day_count = all_schedules.filter(weekday=weekday_num, shift='day').count()
        night_count = all_schedules.filter(weekday=weekday_num, shift='night').count()
        off_count = all_schedules.filter(weekday=weekday_num, shift='off').count()

        week_preview.append({
            'date': day_date,
            'weekday_name': weekday_names[day_idx],
            'day_count': day_count,
            'night_count': night_count,
            'off_count': off_count,
        })

    # 构建发送到日排班的日期选项
    push_date_options = []
    for day_idx in range(7):
        day_date = week_start + timedelta(days=day_idx)
        push_date_options.append({
            'date': day_date,
            'weekday_name': weekday_names[day_idx],
        })

    return render(request, 'schedule/weekly_schedule.html', {
        'week_start': week_start,
        'week_end': week_end,
        'prev_week': prev_week,
        'next_week': next_week,
        'current_week_start': current_week_start,
        'week_dates': week_dates,
        'nurse_rows': nurse_rows,
        'nurse_groups': nurse_groups,
        'weekday_names': weekday_names,
        'week_preview': week_preview,
        'push_date_options': push_date_options,
    })


@require_http_methods(["POST"])
def weekly_schedule_save(request):
    """保存周排班"""
    week_start_str = request.POST.get('week_start_date')
    week_start = datetime.strptime(week_start_str, '%Y-%m-%d').date()

    # 获取所有在职护士
    nurses = Nurse.objects.filter(is_active=True)

    # 遍历每天每个护士的排班
    for nurse in nurses:
        for weekday in range(1, 8):
            shift = request.POST.get(f'shift_{nurse.id}_{weekday}')
            if shift:
                # 检查是否已存在排班记录
                schedule, created = WeeklySchedule.objects.update_or_create(
                    week_start_date=week_start,
                    weekday=weekday,
                    nurse=nurse,
                    defaults={'shift': shift}
                )

    messages.success(request, f'{week_start} 周排班保存成功！')
    return redirect(f'/schedule/weekly/?week_start={week_start_str}')


@require_http_methods(["POST"])
def push_week_to_daily(request):
    """从周排班发送到日排班（生成上班人员列表）"""
    week_start_str = request.POST.get('week_start_date')
    push_date_str = request.POST.get('push_date')

    week_start = datetime.strptime(week_start_str, '%Y-%m-%d').date()
    schedule_date = datetime.strptime(push_date_str, '%Y-%m-%d').date()

    # 获取该天的白班护士列表
    day_schedules = WeeklySchedule.objects.filter(
        week_start_date=week_start,
        weekday=schedule_date.weekday() + 1,
        shift='day'
    ).select_related('nurse', 'nurse__group')

    nurses_on_duty = [s.nurse for s in day_schedules]

    if not nurses_on_duty:
        messages.warning(request, f'{push_date_str} 没有白班护士，请先在周排班中设置！')
        return redirect(f'/schedule/weekly/?week_start={week_start_str}')

    # 获取或创建日排班
    daily_schedule, created = DailySchedule.objects.get_or_create(
        schedule_date=schedule_date,
        defaults={'week_start_date': week_start}
    )

    # 获取所有启用的手术间
    rooms = OperatingRoom.objects.filter(is_active=True).order_by('room_number')

    # 为每个手术间创建空的日排班详情（等待手动分配）
    for room in rooms:
        DailyScheduleDetail.objects.get_or_create(
            daily_schedule=daily_schedule,
            room=room,
            defaults={}
        )

    messages.success(request, f'{push_date_str} 已生成日排班，共 {len(nurses_on_duty)} 名白班护士待分配！')
    return redirect(f'/schedule/daily/?date={push_date_str}')


def push_date_from_week(request):
    """从周排班推送单日到日排班（GET请求）"""
    date_str = request.GET.get('date')

    if not date_str:
        messages.error(request, '请指定日期！')
        return redirect('/schedule/daily/weekly/')

    schedule_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    week_start = get_week_start_date(date_str)

    # 获取该天的白班护士列表
    day_schedules = WeeklySchedule.objects.filter(
        week_start_date=week_start,
        weekday=schedule_date.weekday() + 1,
        shift='day'
    ).select_related('nurse', 'nurse__group')

    nurses_on_duty = [s.nurse for s in day_schedules]

    if not nurses_on_duty:
        messages.warning(request, f'{date_str} 没有白班护士，请先在周排班中设置！')
        return redirect(f'/schedule/weekly/?week_start={week_start.strftime("%Y-%m-%d")}')

    # 获取或创建日排班
    daily_schedule, created = DailySchedule.objects.get_or_create(
        schedule_date=schedule_date,
        defaults={'week_start_date': week_start}
    )

    # 获取所有启用的手术间
    rooms = OperatingRoom.objects.filter(is_active=True).order_by('room_number')

    # 为每个手术间创建空的日排班详情（等待手动分配）
    for room in rooms:
        DailyScheduleDetail.objects.get_or_create(
            daily_schedule=daily_schedule,
            room=room,
            defaults={}
        )

    messages.success(request, f'{date_str} 已生成日排班，共 {len(nurses_on_duty)} 名白班护士待分配！')
    return redirect(f'/schedule/daily/?date={date_str}')


def get_nurses_by_shift(request):
    """获取某天某个班次的护士列表（用于日排班推送）"""
    week_start_str = request.GET.get('week_start')
    weekday = int(request.GET.get('weekday', 1))
    shift = request.GET.get('shift', 'day')

    if not week_start_str:
        return JsonResponse({'error': '缺少周开始日期'}, status=400)

    week_start = datetime.strptime(week_start_str, '%Y-%m-%d').date()

    # 获取该天该班次的护士列表
    schedules = WeeklySchedule.objects.filter(
        week_start_date=week_start,
        weekday=weekday,
        shift=shift
    ).select_related('nurse', 'nurse__group')

    data = [{
        'id': s.nurse.id,
        'name': s.nurse.name,
        'employee_id': s.nurse.employee_id,
        'group': s.nurse.group.name if s.nurse.group else '',
        'role': s.nurse.role,
        'role_display': s.nurse.get_role_display()
    } for s in schedules]

    return JsonResponse(data, safe=False)


# ==================== 日排班相关 ====================

def daily_schedule_list(request):
    """日排班列表"""
    schedule_date_str = request.GET.get('date')
    if schedule_date_str:
        schedule_date = datetime.strptime(schedule_date_str, '%Y-%m-%d').date()
    else:
        schedule_date = timezone.now().date()

    # 获取对应的周开始日期
    week_start = get_week_start_date(schedule_date.strftime('%Y-%m-%d'))

    # 获取或创建日排班记录
    daily_schedule, created = DailySchedule.objects.get_or_create(
        schedule_date=schedule_date,
        defaults={'week_start_date': week_start}
    )

    # 获取所有手术间
    rooms = OperatingRoom.objects.filter(is_active=True).order_by('room_number')

    # 自动为每个手术间创建日排班详情记录（如果不存在）
    for room in rooms:
        DailyScheduleDetail.objects.get_or_create(
            daily_schedule=daily_schedule,
            room=room,
            defaults={}
        )

    # 获取所有手术间和已分配的护士（包含第二护士）
    details = {d.room_id: d for d in daily_schedule.details.select_related(
        'scrub_nurse', 'scrub_nurse2', 'circulating_nurse', 'circulating_nurse2'
    )}

    # 获取该天的排班护士（白班）
    day_schedules = WeeklySchedule.objects.filter(
        week_start_date=week_start,
        weekday=schedule_date.weekday() + 1,
        shift='day'
    ).select_related('nurse', 'nurse__group')

    # 收集已分配的护士ID（在日排班中已分配的护士不能重复选择）
    assigned_nurse_ids = set()
    for detail in details.values():
        if detail.scrub_nurse_id:
            assigned_nurse_ids.add(detail.scrub_nurse_id)
        if detail.scrub_nurse2_id:
            assigned_nurse_ids.add(detail.scrub_nurse2_id)
        if detail.circulating_nurse_id:
            assigned_nurse_ids.add(detail.circulating_nurse_id)
        if detail.circulating_nurse2_id:
            assigned_nurse_ids.add(detail.circulating_nurse2_id)

    # 排除已分配的护士
    available_nurses = [{
        'id': s.nurse.id,
        'name': s.nurse.name,
        'employee_id': s.nurse.employee_id,
        'group': s.nurse.group.name if s.nurse.group else '',
        'role': s.nurse.role,
        'is_assigned': s.nurse.id in assigned_nurse_ids
    } for s in day_schedules]

    # 计算前后日期
    prev_date = schedule_date - timedelta(days=1)
    next_date = schedule_date + timedelta(days=1)

    # 星期几
    weekday_names = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    weekday_name = weekday_names[schedule_date.weekday()]

    # 构建手术间列表，每个包含详情
    room_data = []
    for room in rooms:
        detail = details.get(room.id)
        room_data.append({
            'room': room,
            'detail': detail
        })

    # 统计已分配和未分配护士数量
    total_nurses = len(available_nurses)
    assigned_count = len(assigned_nurse_ids)
    unassigned_count = total_nurses - assigned_count

    # 计算完成率
    total_required = len(rooms) * 4 if rooms else 1  # 每个手术间需要4个护士
    completion_rate = int((assigned_count / max(total_required, 1)) * 100) if total_required > 0 else 0
    # 环形进度条偏移量 (264是周长)
    completion_offset = 264 - int(264 * completion_rate / 100)

    # 今天的日期
    today = timezone.now().date()

    return render(request, 'schedule/daily_schedule.html', {
        'schedule_date': schedule_date,
        'week_start': week_start,
        'daily_schedule': daily_schedule,
        'room_data': room_data,
        'available_nurses': available_nurses,
        'prev_date': prev_date,
        'next_date': next_date,
        'weekday_name': weekday_name,
        'today': today,
        'total_nurses': total_nurses,
        'assigned_count': assigned_count,
        'unassigned_count': unassigned_count,
        'completion_rate': completion_rate,
        'completion_offset': completion_offset,
    })


def daily_schedule_weekly(request):
    """周视图日排班 - 同时查看和编辑一周7天的日排班"""
    # 获取周开始日期
    week_start_str = request.GET.get('week_start')
    if week_start_str:
        week_start = datetime.strptime(week_start_str, '%Y-%m-%d').date()
    else:
        week_start = get_week_start_date()

    week_end = week_start + timedelta(days=6)
    today = timezone.now().date()
    current_week_start = get_week_start_date()

    # 上一周和下一周
    prev_week_start = week_start - timedelta(days=7)
    next_week_start = week_start + timedelta(days=7)

    # 星期名称
    weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']

    # 获取所有手术间
    rooms = OperatingRoom.objects.filter(is_active=True).order_by('room_number')

    # 获取一周每天的数据
    week_days = []
    for day_idx in range(7):
        schedule_date = week_start + timedelta(days=day_idx)

        # 获取或创建日排班记录
        daily_schedule, created = DailySchedule.objects.get_or_create(
            schedule_date=schedule_date,
            defaults={'week_start_date': week_start}
        )

        # 获取已分配的护士
        details = daily_schedule.details.select_related(
            'scrub_nurse', 'scrub_nurse2', 'circulating_nurse', 'circulating_nurse2', 'room'
        )

        # 统计
        assigned_count = 0
        room_data = []
        for room in rooms:
            detail = next((d for d in details if d.room_id == room.id), None)
            is_assigned = False
            if detail:
                if detail.scrub_nurse or detail.scrub_nurse2 or detail.circulating_nurse or detail.circulating_nurse2:
                    is_assigned = True
                    assigned_count += 1

            room_data.append({
                'room': room,
                'detail': detail,
                'is_assigned': is_assigned,
            })

        # 获取白班护士列表（从周排班获取）
        day_schedules = WeeklySchedule.objects.filter(
            week_start_date=week_start,
            weekday=schedule_date.weekday() + 1,
            shift='day'
        ).select_related('nurse', 'nurse__group')

        available_nurses = [{
            'id': s.nurse.id,
            'name': s.nurse.name,
            'employee_id': s.nurse.employee_id,
            'group': s.nurse.group.name if s.nurse.group else '',
        } for s in day_schedules]

        week_days.append({
            'date': schedule_date,
            'day': schedule_date.day,
            'weekday': schedule_date.weekday(),
            'weekday_name': weekday_names[schedule_date.weekday()],
            'is_today': schedule_date == today,
            'daily_schedule': daily_schedule,
            'assigned_count': assigned_count,
            'total_rooms': len(rooms),
            'room_data': room_data,
            'available_nurses': available_nurses,
            'is_published': daily_schedule.is_published,
        })

    return render(request, 'schedule/daily_schedule_weekly.html', {
        'week_start': week_start,
        'week_end': week_end,
        'week_days': week_days,
        'today': today,
        'current_week_start': current_week_start,
        'prev_week_start': prev_week_start,
        'next_week_start': next_week_start,
    })


@require_http_methods(["POST"])
def push_to_daily(request):
    """从周排班推送护士到日排班"""
    schedule_date_str = request.POST.get('schedule_date')
    schedule_date = datetime.strptime(schedule_date_str, '%Y-%m-%d').date()
    week_start = get_week_start_date(schedule_date_str)

    # 获取或创建日排班
    daily_schedule, created = DailySchedule.objects.get_or_create(
        schedule_date=schedule_date,
        defaults={'week_start_date': week_start}
    )

    # 获取所有启用的手术间
    rooms = OperatingRoom.objects.filter(is_active=True)

    # 获取该天白班的护士
    day_schedules = WeeklySchedule.objects.filter(
        week_start_date=week_start,
        weekday=schedule_date.weekday() + 1,
        shift='day'
    ).select_related('nurse')

    # 获取已绑定手术间的组长
    leader_bindings = RoomLeaderBinding.objects.filter(is_active=True).select_related('room', 'leader')

    # 分配护士到手术间
    available_leader_ids = {b.leader_id: b.room_id for b in leader_bindings}

    # 先处理有绑定组长的手术间
    for binding in leader_bindings:
        room = binding.room
        leader = binding.leader

        detail, _ = DailyScheduleDetail.objects.update_or_create(
            daily_schedule=daily_schedule,
            room=room,
            defaults={
                'circulating_nurse': leader,  # 组长默认做巡回护士
            }
        )

    # 剩余护士分配到其他手术间
    assigned_nurse_ids = set([b.leader_id for b in leader_bindings])
    available_nurses = [s.nurse for s in day_schedules if s.nurse.id not in assigned_nurse_ids]

    # 分配到没有组长的手术间
    rooms_without_leader = rooms.exclude(
        id__in=[b.room_id for b in leader_bindings]
    )

    nurse_idx = 0
    for room in rooms_without_leader:
        if nurse_idx >= len(available_nurses):
            break

        scrub_nurse = available_nurses[nurse_idx]
        nurse_idx += 1

        if nurse_idx >= len(available_nurses):
            break

        circulating_nurse = available_nurses[nurse_idx]
        nurse_idx += 1

        DailyScheduleDetail.objects.update_or_create(
            daily_schedule=daily_schedule,
            room=room,
            defaults={
                'scrub_nurse': scrub_nurse,
                'circulating_nurse': circulating_nurse,
            }
        )

    messages.success(request, f'{schedule_date} 日排班已从周排班推送！')
    return redirect(f'/schedule/daily/?date={schedule_date_str}')


@require_http_methods(["POST"])
def update_daily_schedule_detail(request):
    """更新日排班中单个手术间的护士分配"""
    detail_id = request.POST.get('detail_id')
    nurse_type = request.POST.get('nurse_type')  # scrub, scrub2, circulating, circulating2
    nurse_id = request.POST.get('nurse_id')

    detail = get_object_or_404(DailyScheduleDetail, pk=detail_id)

    # 检查是否已锁定
    if detail.is_locked:
        return JsonResponse({'success': False, 'error': '该手术间已锁定，无法修改'})

    # 检查护士是否被锁定（已被分配到其他锁定房间）
    if nurse_id:
        nurse = get_object_or_404(Nurse, pk=nurse_id)
        # 检查护士是否在其他已锁定的房间被使用
        locked_rooms = DailyScheduleDetail.objects.filter(
            daily_schedule=detail.daily_schedule,
            is_locked=True
        ).filter(
            Q(scrub_nurse=nurse) | Q(scrub_nurse2=nurse) |
            Q(circulating_nurse=nurse) | Q(circulating_nurse2=nurse)
        )
        if locked_rooms.exists():
            return JsonResponse({'success': False, 'error': f'护士 {nurse.name} 已被分配到其他锁定房间'})

    if nurse_id:
        nurse = get_object_or_404(Nurse, pk=nurse_id)
        if nurse_type == 'scrub':
            detail.scrub_nurse = nurse
        elif nurse_type == 'scrub2':
            detail.scrub_nurse2 = nurse
        elif nurse_type == 'circulating':
            detail.circulating_nurse = nurse
        elif nurse_type == 'circulating2':
            detail.circulating_nurse2 = nurse
    else:
        # 清除护士
        if nurse_type == 'scrub':
            detail.scrub_nurse = None
        elif nurse_type == 'scrub2':
            detail.scrub_nurse2 = None
        elif nurse_type == 'circulating':
            detail.circulating_nurse = None
        elif nurse_type == 'circulating2':
            detail.circulating_nurse2 = None

    detail.save()

    return JsonResponse({'success': True})


@require_http_methods(["POST"])
def publish_daily_schedule(request):
    """发布日排班"""
    schedule_date_str = request.POST.get('schedule_date')
    schedule_date = datetime.strptime(schedule_date_str, '%Y-%m-%d').date()

    daily_schedule = get_object_or_404(DailySchedule, schedule_date=schedule_date)
    daily_schedule.is_published = True
    daily_schedule.save()

    messages.success(request, f'{schedule_date} 日排班已发布！')
    return redirect(f'/schedule/daily/?date={schedule_date_str}')


@require_http_methods(["POST"])
def lock_daily_schedule_detail(request):
    """锁定/解锁手术间"""
    detail_id = request.POST.get('detail_id')
    action = request.POST.get('action')  # 'lock' or 'unlock'

    detail = get_object_or_404(DailyScheduleDetail, pk=detail_id)

    if action == 'lock':
        detail.is_locked = True
        detail.locked_at = timezone.now()
        # 锁定所有已分配的护士
        nurses = [detail.scrub_nurse, detail.scrub_nurse2,
                  detail.circulating_nurse, detail.circulating_nurse2]
        for nurse in nurses:
            if nurse:
                detail.locked_nurses.add(nurse)
        detail.save()
        return JsonResponse({'success': True, 'message': '手术间已锁定'})
    else:
        detail.is_locked = False
        detail.locked_at = None
        detail.locked_nurses.clear()
        detail.save()
        return JsonResponse({'success': True, 'message': '手术间已解锁'})


def get_locked_nurses(request):
    """获取当前日排班中所有锁定的护士ID列表"""
    schedule_date_str = request.GET.get('date')
    if schedule_date_str:
        schedule_date = datetime.strptime(schedule_date_str, '%Y-%m-%d').date()
    else:
        schedule_date = timezone.now().date()

    daily_schedule = DailySchedule.objects.filter(schedule_date=schedule_date).first()
    if not daily_schedule:
        return JsonResponse({'locked_nurse_ids': []})

    # 获取所有已锁定的护士ID
    locked_nurse_ids = []
    for detail in daily_schedule.details.filter(is_locked=True):
        for nurse in detail.locked_nurses.all():
            locked_nurse_ids.append(nurse.id)

    return JsonResponse({'locked_nurse_ids': list(set(locked_nurse_ids))})


# ==================== 批量排班功能 ====================

@require_http_methods(["POST"])
def batch_weekly_schedule(request):
    """批量设置周排班"""
    week_start_str = request.POST.get('week_start_date')
    week_start = datetime.strptime(week_start_str, '%Y-%m-%d').date()

    batch_type = request.POST.get('batch_type')  # 'by_day' or 'by_nurse'
    shift = request.POST.get('shift')

    if batch_type == 'by_day':
        # 按天批量设置：设置某天所有护士的班次
        weekdays = request.POST.getlist('weekdays')
        for weekday in weekdays:
            weekday = int(weekday)
            nurses = Nurse.objects.filter(is_active=True)
            for nurse in nurses:
                WeeklySchedule.objects.update_or_create(
                    week_start_date=week_start,
                    weekday=weekday,
                    nurse=nurse,
                    defaults={'shift': shift}
                )
        messages.success(request, f'已批量设置 {len(weekdays)} 天的班次为 {shift}！')

    elif batch_type == 'by_nurse':
        # 按护士批量设置：设置某护士连续多天的班次
        nurse_id = request.POST.get('nurse_id')
        if not nurse_id:
            messages.error(request, '请选择护士！')
            return redirect(f'/schedule/weekly/?week_start={week_start_str}')

        nurse = get_object_or_404(Nurse, pk=nurse_id)
        weekdays = request.POST.getlist('weekdays')
        for weekday in weekdays:
            weekday = int(weekday)
            WeeklySchedule.objects.update_or_create(
                week_start_date=week_start,
                weekday=weekday,
                nurse=nurse,
                defaults={'shift': shift}
            )
        messages.success(request, f'已批量设置护士 {nurse.name} 的 {len(weekdays)} 天班次为 {shift}！')

    return redirect(f'/schedule/weekly/?week_start={week_start_str}')


@require_http_methods(["POST"])
def batch_weekly_schedule_by_group(request):
    """按组批量排班"""
    week_start_str = request.POST.get('week_start_date')
    week_start = datetime.strptime(week_start_str, '%Y-%m-%d').date()
    group_id = request.POST.get('group_id')
    shift_pattern = request.POST.get('shift_pattern')  # 班种分配模式: 'day_heavy', 'night_heavy', 'balanced'

    if not group_id:
        messages.error(request, '请选择护士分组！')
        return redirect(f'/schedule/weekly/?week_start={week_start_str}')

    group = get_object_or_404(NurseGroup, pk=group_id)
    nurses = Nurse.objects.filter(group=group, is_active=True).order_by('employee_id')

    if not nurses.exists():
        messages.warning(request, f'分组 {group.name} 中没有在职护士！')
        return redirect(f'/schedule/weekly/?week_start={week_start_str}')

    # 根据班种分配模式生成排班
    # 白班多: 1白1夜2休 -> 夜班多: 1夜2休1白 -> 均衡: 白夜休休
    patterns = {
        'day_heavy': ['day', 'night', 'off', 'off', 'day', 'night', 'off'],
        'night_heavy': ['night', 'off', 'off', 'day', 'night', 'off', 'off'],
        'balanced': ['day', 'night', 'off', 'off', 'day', 'night', 'off'],
        'two_day_two_off': ['day', 'day', 'off', 'off', 'day', 'day', 'off'],
        'three_day_one_off': ['day', 'day', 'day', 'off', 'day', 'day', 'day'],
    }

    pattern = patterns.get(shift_pattern, patterns['balanced'])

    # 护士轮转起始位置
    start_offset = int(request.POST.get('start_offset', 0))

    for i, nurse in enumerate(nurses):
        # 每个护士使用不同的轮转起始位置
        offset = (i + start_offset) % len(pattern)
        rotated_pattern = pattern[offset:] + pattern[:offset]

        for weekday, shift in enumerate(rotated_pattern, 1):
            WeeklySchedule.objects.update_or_create(
                week_start_date=week_start,
                weekday=weekday,
                nurse=nurse,
                defaults={'shift': shift}
            )

    messages.success(request, f'已为分组 {group.name} 的 {nurses.count()} 名护士生成周排班！')
    return redirect(f'/schedule/weekly/?week_start={week_start_str}')


def auto_generate_weekly_schedule(request):
    """自动生成周排班 - 规律轮转"""
    week_start_str = request.GET.get('week_start_date')
    if not week_start_str:
        week_start = get_week_start_date()
    else:
        week_start = datetime.strptime(week_start_str, '%Y-%m-%d').date()

    group_id = request.GET.get('group_id')

    nurses = Nurse.objects.filter(is_active=True)
    if group_id:
        nurses = nurses.filter(group_id=group_id)

    nurses = list(nurses.order_by('employee_id'))

    if not nurses:
        return JsonResponse({'success': False, 'error': '没有在职护士'})

    # 规律轮转模式
    # 模式1: 白班为主 - 1白1夜2休
    # 模式2: 夜班为主 - 1夜2休1白
    # 模式3: 均衡 - 白夜休休
    patterns = [
        ['day', 'night', 'off', 'off', 'day', 'night', 'off'],  # 白班多
        ['night', 'off', 'off', 'day', 'night', 'off', 'off'],  # 夜班多
        ['day', 'night', 'off', 'off', 'day', 'night', 'off'],  # 均衡
    ]

    generated_count = 0
    for i, nurse in enumerate(nurses):
        pattern = patterns[i % len(patterns)]
        for weekday, shift in enumerate(pattern, 1):
            obj, created = WeeklySchedule.objects.update_or_create(
                week_start_date=week_start,
                weekday=weekday,
                nurse=nurse,
                defaults={'shift': shift}
            )
            if created or obj:
                generated_count += 1

    return JsonResponse({
        'success': True,
        'message': f'已为 {len(nurses)} 名护士自动生成周排班！'
    })


# ==================== 班种管理 ====================

@require_http_methods(["POST"])
def shift_type_create(request):
    """创建班种"""
    name = request.POST.get('name')
    code = request.POST.get('code')
    color = request.POST.get('color', '#3498db')
    start_time = request.POST.get('start_time')
    end_time = request.POST.get('end_time')
    is_night = request.POST.get('is_night') == 'on'
    description = request.POST.get('description', '')

    shift_type = ShiftType.objects.create(
        name=name,
        code=code,
        color=color,
        start_time=start_time,
        end_time=end_time,
        is_night=is_night,
        description=description
    )

    messages.success(request, f'班种 {name} 创建成功！')
    return redirect('home')


@require_http_methods(["POST"])
def shift_type_delete(request):
    """删除班种"""
    shift_type_id = request.POST.get('shift_type_id')
    shift_type = get_object_or_404(ShiftType, pk=shift_type_id)
    name = shift_type.name
    shift_type.delete()
    messages.success(request, f'班种 {name} 已删除！')
    return redirect('home')


def get_shift_types(request):
    """获取所有班种"""
    shift_types = ShiftType.objects.filter(is_active=True)
    data = [{
        'id': st.id,
        'name': st.name,
        'code': st.code,
        'color': st.color,
        'start_time': st.start_time.strftime('%H:%M') if st.start_time else '',
        'end_time': st.end_time.strftime('%H:%M') if st.end_time else '',
        'is_night': st.is_night,
        'description': st.description,
    } for st in shift_types]
    return JsonResponse(data, safe=False)


# ==================== 导出功能 ====================

def export_weekly_schedule(request):
    """导出周排班为Excel"""
    week_start_str = request.GET.get('week_start')
    if week_start_str:
        week_start = datetime.strptime(week_start_str, '%Y-%m-%d').date()
    else:
        week_start = get_week_start_date()

    week_end = week_start + timedelta(days=6)

    # 获取数据
    nurses = Nurse.objects.filter(is_active=True).select_related('group')
    all_schedules = WeeklySchedule.objects.filter(
        week_start_date=week_start
    )

    # 构建数据
    nurse_schedules = {}
    for s in all_schedules:
        nurse_schedules.setdefault(s.nurse_id, ['', '', '', '', '', '', ''])
        nurse_schedules[s.nurse_id][s.weekday - 1] = s.shift

    # 创建Excel
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "周排班"

    # 标题行
    headers = ['护士', '分组', '角色', '周一', '周二', '周三', '周四', '周五', '周六', '周日']
    ws.append(headers)

    # 设置表头样式
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')

    # 数据行
    weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    for nurse in nurses:
        shifts = nurse_schedules.get(nurse.id, ['', '', '', '', '', '', ''])
        shift_display = []
        for s in shifts:
            if s == 'day':
                shift_display.append('白班')
            elif s == 'night':
                shift_display.append('夜班')
            elif s == 'off':
                shift_display.append('休息')
            else:
                shift_display.append('')

        row = [
            nurse.name,
            nurse.group.name if nurse.group else '-',
            '组长' if nurse.role == 'leader' else '组员',
        ] + shift_display
        ws.append(row)

    # 设置列宽
    ws.column_dimensions['A'].width = 12
    ws.column_dimensions['B'].width = 12
    ws.column_dimensions['C'].width = 8
    for col in ['D', 'E', 'F', 'G', 'H', 'I', 'J']:
        ws.column_dimensions[col].width = 10

    # 响应
    from django.http import HttpResponse
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f'周排班_{week_start.strftime("%Y%m%d")}.xlsx'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def export_daily_schedule(request):
    """导出日排班为Excel"""
    schedule_date_str = request.GET.get('date')
    if schedule_date_str:
        schedule_date = datetime.strptime(schedule_date_str, '%Y-%m-%d').date()
    else:
        schedule_date = timezone.now().date()

    week_start = get_week_start_date(schedule_date.strftime('%Y-%m-%d'))

    # 获取数据
    daily_schedule = DailySchedule.objects.filter(schedule_date=schedule_date).first()
    if not daily_schedule:
        messages.error(request, '该日期没有日排班数据！')
        return redirect(f'/schedule/daily/?date={schedule_date_str}')

    rooms = OperatingRoom.objects.filter(is_active=True).order_by('room_number')
    details = {d.room_id: d for d in daily_schedule.details.select_related(
        'scrub_nurse', 'scrub_nurse2', 'circulating_nurse', 'circulating_nurse2'
    )}

    # 创建Excel
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "日排班"

    # 标题行
    headers = ['手术间', '洗手护士1', '洗手护士2', '巡回护士1', '巡回护士2']
    ws.append(headers)

    # 设置表头样式
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')

    # 数据行
    for room in rooms:
        detail = details.get(room.id)
        if detail:
            row = [
                room.room_number,
                detail.scrub_nurse.name if detail.scrub_nurse else '',
                detail.scrub_nurse2.name if detail.scrub_nurse2 else '',
                detail.circulating_nurse.name if detail.circulating_nurse else '',
                detail.circulating_nurse2.name if detail.circulating_nurse2 else '',
            ]
        else:
            row = [room.room_number, '', '', '', '']
        ws.append(row)

    # 设置列宽
    ws.column_dimensions['A'].width = 12
    for col in ['B', 'C', 'D', 'E']:
        ws.column_dimensions[col].width = 15

    # 响应
    from django.http import HttpResponse
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f'日排班_{schedule_date.strftime("%Y%m%d")}.xlsx'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response
