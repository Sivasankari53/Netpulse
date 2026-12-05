from django.db.models import Q
from django.shortcuts import render
from django.urls import reverse

from .models import Device


def dashboard(request):
    devices = Device.objects.all()
    context = {
        "total_devices": devices.count(),
        "online_count": devices.filter(status=Device.Status.ONLINE).count(),
        "offline_count": devices.filter(status=Device.Status.OFFLINE).count(),
        "location_count": devices.values("location").distinct().count(),
        "recent_devices": devices[:5],
        "admin_add_url": reverse("admin:devices_device_add"),
    }
    return render(request, "devices/dashboard.html", context)


def device_list(request):
    devices = Device.objects.all()
    search = request.GET.get("search", "").strip()
    device_type = request.GET.get("device_type", "")
    status = request.GET.get("status", "")
    if search:
        devices = devices.filter(
            Q(device_name__icontains=search)
            | Q(device_id__icontains=search)
            | Q(ip_address__icontains=search)
            | Q(location__icontains=search)
        )
    if device_type in Device.DeviceType.values:
        devices = devices.filter(device_type=device_type)
    else:
        device_type = ""
    if status in Device.Status.values:
        devices = devices.filter(status=status)
    else:
        status = ""
    return render(request, "devices/device_list.html", {
        "devices": devices,
        "search": search,
        "selected_type": device_type,
        "selected_status": status,
        "device_types": Device.DeviceType.choices,
        "statuses": Device.Status.choices,
        "admin_add_url": reverse("admin:devices_device_add"),
    })