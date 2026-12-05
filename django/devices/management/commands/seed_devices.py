from django.core.management.base import BaseCommand

from devices.models import Device


SEED_ROWS = [
    ("RTR-CH-01", "Chennai Core Router", "Router", "10.40.1.1", "Chennai", "Online"),
    ("RTR-BL-02", "Bengaluru Branch Router", "Router", "10.40.2.1", "Bengaluru", "Offline"),
    ("RTR-HY-03", "Hyderabad Edge Router", "Router", "10.40.3.1", "Hyderabad", "Online"),
    ("RTR-CB-04", "Coimbatore Lab Router", "Router", "10.40.4.1", "Coimbatore", "Online"),
    ("RTR-MU-05", "Mumbai WAN Router", "Router", "10.40.5.1", "Mumbai", "Offline"),
    ("SW-CH-01", "Chennai Floor Switch", "Switch", "10.40.1.21", "Chennai", "Online"),
    ("SW-BL-02", "Bengaluru Access Switch", "Switch", "10.40.2.21", "Bengaluru", "Online"),
    ("SW-HY-03", "Hyderabad Core Switch", "Switch", "10.40.3.21", "Hyderabad", "Offline"),
    ("SW-CB-04", "Coimbatore Lab Switch", "Switch", "10.40.4.21", "Coimbatore", "Online"),
    ("SW-MU-05", "Mumbai Access Switch", "Switch", "10.40.5.21", "Mumbai", "Online"),
    ("SRV-CH-01", "Chennai Application Server", "Server", "172.20.1.10", "Chennai", "Online"),
    ("SRV-BL-02", "Bengaluru Database Server", "Server", "172.20.2.10", "Bengaluru", "Online"),
    ("SRV-HY-03", "Hyderabad Backup Server", "Server", "172.20.3.10", "Hyderabad", "Offline"),
    ("SRV-CB-04", "Coimbatore File Server", "Server", "172.20.4.10", "Coimbatore", "Online"),
    ("SRV-MU-05", "Mumbai Monitoring Server", "Server", "172.20.5.10", "Mumbai", "Online"),
]


class Command(BaseCommand):
    help = "Insert the NetPulse demo inventory without changing existing records."

    def handle(self, *args, **options):
        created = 0
        existing = 0
        for device_id, name, device_type, ip, location, status in SEED_ROWS:
            _, was_created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    "device_name": name,
                    "device_type": device_type,
                    "ip_address": ip,
                    "location": location,
                    "status": status,
                },
            )
            created += int(was_created)
            existing += int(not was_created)
        self.stdout.write(self.style.SUCCESS(
            f"Seed complete: created={created}, existing={existing}, total={Device.objects.count()}"
        ))