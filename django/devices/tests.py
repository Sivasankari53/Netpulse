from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .management.commands.seed_devices import SEED_ROWS
from .models import Device


class DeviceModelTests(TestCase):
    def test_defaults_unique_id_and_display(self):
        device = Device.objects.create(
            device_id="RTR-TEST", device_name="Test Router", device_type="Router",
            ip_address="192.168.10.1", location="Chennai",
        )
        self.assertEqual(device.status, Device.Status.ONLINE)
        self.assertEqual(str(device), "RTR-TEST - Test Router")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Device.objects.create(
                    device_id="RTR-TEST", device_name="Duplicate", device_type="Router",
                    ip_address="192.168.10.2", location="Chennai",
                )


class DashboardTests(TestCase):
    def test_dashboard_counts_and_empty_state(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_devices"], 0)
        self.assertEqual(response.context["location_count"], 0)

    def test_search_and_filters(self):
        Device.objects.create(device_id="RTR-A", device_name="North Router", device_type="Router", ip_address="10.0.0.1", location="Chennai")
        Device.objects.create(device_id="SW-B", device_name="North Switch", device_type="Switch", ip_address="10.0.0.2", location="Chennai", status="Offline")
        response = self.client.get(reverse("device_list"), {"search": "North", "device_type": "Switch", "status": "Offline"})
        self.assertEqual(list(response.context["devices"].values_list("device_id", flat=True)), ["SW-B"])

    def test_add_device_link_and_empty_inventory(self):
        response = self.client.get(reverse("device_list"))
        self.assertContains(response, reverse("admin:devices_device_add"))
        self.assertContains(response, "No devices match")

    def test_seed_is_idempotent_and_preserves_existing(self):
        Device.objects.create(device_id="LEARNER-1", device_name="Learner Record", device_type="Router", ip_address="192.168.99.1", location="Test Lab")
        call_command("seed_devices", verbosity=0)
        call_command("seed_devices", verbosity=0)
        self.assertEqual(Device.objects.count(), 16)
        self.assertTrue(Device.objects.filter(device_id="LEARNER-1").exists())
        self.assertEqual(Device.objects.filter(status="Online").count(), 12)
        self.assertEqual(Device.objects.filter(status="Offline").count(), 4)
        demo_ids = [row[0] for row in SEED_ROWS]
        demo_devices = Device.objects.filter(device_id__in=demo_ids)
        self.assertEqual(demo_devices.filter(device_type="Router").count(), 5)
        self.assertEqual(demo_devices.filter(device_type="Switch").count(), 5)
        self.assertEqual(demo_devices.filter(device_type="Server").count(), 5)
        self.assertEqual(demo_devices.values("location").distinct().count(), 5)