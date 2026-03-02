"""Security service modules."""

from nss.services.dns_filtering import DnsFilteringService
from nss.services.ddos_protection import DdosProtectionService
from nss.services.vuln_scanning import VulnScanningService
from nss.services.compliance import ComplianceService
from nss.services.siem import SiemService
from nss.services.monitoring import MonitoringService
from nss.services.backup import BackupService
from nss.services.firewall import FirewallService
from nss.services.ids_ips import IdsIpsService
from nss.services.vpn import VpnService
from nss.services.edr import EdrService
from nss.services.email_security import EmailSecurityService

SERVICE_MAP = {
    "dns-filtering": DnsFilteringService,
    "ddos-protection": DdosProtectionService,
    "vuln-scanning": VulnScanningService,
    "compliance": ComplianceService,
    "siem": SiemService,
    "monitoring": MonitoringService,
    "backup": BackupService,
    "firewall": FirewallService,
    "ids-ips": IdsIpsService,
    "vpn": VpnService,
    "edr": EdrService,
    "email-security": EmailSecurityService,
}

ALL_SERVICES = list(SERVICE_MAP.keys())
