# Network & Security Services We Can Provide on a Friendly Budget

> Third-party MSPs and MSSPs charge a premium for services that can be built on
> AWS at a fraction of the cost. Below is a breakdown of every major service
> category, what the market charges, what it actually costs us on AWS, and what
> kind of margin we can expect when we offer it ourselves.

---

## At a Glance — The Opportunity

| Service | What MSPs Charge | Our AWS Cost | Gross Margin |
|---|---|---|---|
| DNS / Web Filtering | $5–8/user/mo | $0.04–0.40/user/mo | 80%+ |
| DDoS Protection | $100–500/mo | $0 (Shield Standard) | ~100% |
| Vulnerability Scanning | $500–2,000/mo | $15–50/mo | 90%+ |
| Compliance Monitoring | $2,000–5,000/mo | $50–200/mo | 90%+ |
| SIEM / Log Management | $2,000–5,000/mo | $200–600/mo | 70–90% |
| Network Monitoring | $500–2,000/mo | $20–100/mo | 80–95% |
| Backup & Disaster Recovery | $750–2,500/mo | $200–300/mo | 65–85% |
| Managed Firewall | $150–700/mo | $300–350/mo | 30–55% |
| Intrusion Detection (IDS/IPS) | $500–2,500/mo | $100–400/mo | 60–85% |
| VPN Solutions | $10–20/user/mo | $5–10/user/mo | 50–65% |
| Endpoint Detection (EDR) | $15–25/endpoint/mo | $3–8/endpoint/mo | 50–70% |
| Email Security | $5–15/user/mo | $2–4/user/mo | 50–75% |

---

## 1. DNS Filtering / Web Filtering

### What third parties sell

Block malicious domains, phishing sites, and unwanted content categories at the DNS layer. MSPs white-label products like DNSFilter or WebTitan and resell them.

### Typical market pricing

- DNSFilter MSP cost: **$1.15–$3.00/user/mo**
- WebTitan MSP cost: **~$1.42/user/mo**
- MSPs sell to clients at: **$3–$8/user/mo**

### How we do it on AWS

**Route 53 DNS Firewall**

- $0.60 per million queries
- $0.001/domain/month for custom lists (AWS-managed threat lists are free)
- $1.00/month per rule group

**Our cost for 25 users:** ~$2–$10/month total.

### Why this is a slam dunk

This is the single highest-margin service we can offer. The AWS cost is essentially rounding error, the setup is straightforward, and every business needs it. Package it into every offering.

---

## 2. DDoS Protection

### What third parties sell

Traffic scrubbing, always-on mitigation, and incident response during volumetric attacks.

### Typical market pricing

- Basic (Cloudflare/Sucuri): **$10–$20/site/mo**
- Managed DDoS (AppTrana): **$250/app/mo**
- Enterprise MSSP: **$2,000–$5,000+/mo**

### How we do it on AWS

**AWS Shield Standard** — completely free and automatic for all AWS resources. Handles common L3/L4 attacks out of the box.

Add **AWS WAF** ($5/month per Web ACL + $1/rule + $0.60/million requests) for application-layer protection.

**Our cost:** $0 for basic protection, $5–$10/month with WAF rules on top.

> Shield Advanced exists at $3,000/month but that's overkill for SMBs. Standard is more than enough for our target market.

### Why this is a slam dunk

We're selling protection that literally costs us nothing. Even at a modest $100–$250/month it's pure margin and gives clients genuine peace of mind.

---

## 3. Vulnerability Scanning

### What third parties sell

Regular vulnerability assessments, scan reports, remediation guidance, and compliance documentation.

### Typical market pricing

- One-time assessment: **$1,000–$5,000**
- Full pen test: **$5,000–$15,000**
- Ongoing managed vulnerability management: **$50,000–$200,000/year**
- Per-asset scanning platforms: **$2–$21/asset/month**

### How we do it on AWS

**Amazon Inspector**

- Continuous scanning of EC2, containers, and Lambda functions
- ~$0.01–$1.50/instance/month depending on volume
- 30-day free trial included

Pair with **AWS Security Hub** to consolidate findings into a single dashboard.

**Our cost for 25–50 resources:** ~$15–$50/month.

### Why this works

Selling a $500–$2,000/month service that costs us $15–$50 is an easy win. The value to the client is the expertise — knowing what the scan results mean and how to fix them — not the scanning tool itself.

---

## 4. Compliance Monitoring

### What third parties sell

Continuous compliance checks against HIPAA, PCI DSS, SOC 2, NIST, and CIS frameworks. Audit prep, policy management, and evidence collection.

### Typical market pricing

- Compliance platforms (Vanta, Drata, Sprinto): **$7,000–$15,000+/year**
- Managed compliance from MSSPs: **$2,000–$10,000/month**
- One-time compliance audits: **$10,000–$50,000+**

### How we do it on AWS

| AWS Service | What It Does | Cost |
|---|---|---|
| Security Hub | Consolidated compliance scoring | Included in ~$269/mo bundle |
| AWS Config | Tracks every resource configuration change | $0.003/item recorded |
| AWS Audit Manager | Maps controls to frameworks, collects evidence | $1.25/resource-assessment/mo |
| AWS Artifact | Access to AWS's own compliance certifications | Free |

Built-in standards: CIS Benchmarks, PCI DSS, HIPAA, SOC 2, NIST 800-53.

**Our cost:** ~$50–$200/month.

### Why this works

Compliance is a pain point every regulated business has, and they'll pay handsomely to make it someone else's problem. Our AWS tooling cost is a rounding error compared to what Vanta/Drata charge, and the MSSP markup is enormous. The value we add is interpreting the data, building remediation plans, and handling audit prep.

---

## 5. SIEM / Log Management

### What third parties sell

Security information and event management: log collection, correlation, alerting, dashboards, and 24/7 SOC monitoring.

### Typical market pricing

- Basic managed SIEM: **$500–$3,000/month**
- Mid-tier with SOC: **$3,000–$7,500/month**
- Full MSSP SIEM + SOC: **$5,000–$10,000+/month**
- Per-GB ingested: **$50–$200/GB/month**

### How we do it on AWS

| Component | Service | Cost |
|---|---|---|
| Log storage & search | Amazon OpenSearch (provisioned) | ~$150–$500/mo |
| Log ingestion | CloudWatch Logs | $0.50/GB ingested |
| Log archiving | S3 | $0.023/GB/mo (Standard) |
| Security data lake | Security Lake | Aggregates logs centrally |
| Audit trail | CloudTrail | First trail free |

**Our cost:** ~$200–$600/month for a functional SIEM setup.

### Why this works

This is one of the widest-margin services in security. A $200/month AWS bill sold as a $3,000–$5,000/month managed SIEM is 70–90% gross margin. The key investment is building good detection rules and alert playbooks — once built, they scale across every client.

---

## 6. Network Monitoring

### What third parties sell

24/7 NOC monitoring, uptime tracking, performance metrics, alerting, and proactive issue resolution.

### Typical market pricing

- Per-device: **$5–$25/device/month**
- Small business flat rate: **$75–$150/month**
- Per-user with NOC: **$125–$175/user/month**

### How we do it on AWS

**Amazon CloudWatch**

- Basic EC2 monitoring: Free (5-minute intervals)
- Custom metrics: $0.30/metric/month
- Alarms: $0.10/alarm/month (first 10 free)
- Dashboards: $3/dashboard/month (first 3 free)
- Logs: $0.50/GB ingested, $0.03/GB stored

Add **VPC Flow Logs** ($0.50/GB to CloudWatch, $0.25/GB to S3) for network traffic visibility.

**Our cost:** ~$20–$100/month.

### Why this works

Build a library of CloudWatch dashboards and alarm templates. Deploy them to each client in minutes. Charge $500–$2,000/month for "24/7 network monitoring" that mostly runs itself with automated alerting.

---

## 7. Backup & Disaster Recovery

### What third parties sell

Automated backups, offsite replication, business continuity planning, and rapid recovery. Datto is the dominant MSP tool here.

### Typical market pricing

- Managed BDR per server: **$150–$500/server/month**
- Datto SIRIS appliance + cloud: **$150–$500+/server/month**
- SMB in-house DR: **$75,000–$190,000/year**

### How we do it on AWS

| Component | Service | Cost |
|---|---|---|
| Backup orchestration | AWS Backup | Warm: $0.05/GB/mo, Cold: ~$0.01/GB/mo |
| Disaster recovery | Elastic Disaster Recovery (DRS) | ~$20/server/month |
| Cross-region copy | Data transfer | $0.02–$0.04/GB |
| Restore testing | AWS Backup | $1.50/backup tested |

**Our cost (5 servers, 2TB data):** ~$200–$300/month total.

### Why this works

MSPs charge $750–$2,500/month for comparable coverage. We cut that by 60–80% using AWS native services and pass some of the savings to the client while keeping healthy margin. Disaster recovery is also a service clients rarely cancel — once they have it, they don't want to lose it.

---

## 8. Managed Firewall / Network Security

### What third parties sell

Outsourced firewall management: rule management, patching, monitoring, and incident response.

### Typical market pricing

- Small business: **$150–$300/month**
- Mid-size: **$325–$700/month**
- Setup/onboarding: **~$1,400 one-time**

### How we do it on AWS

**AWS Network Firewall + WAF**

- Network Firewall: $0.395/endpoint/hour (~$288/month per endpoint) + $0.065/GB processed
- WAF: $5/month per Web ACL + $1/rule + $0.60/million requests
- Firewall Manager: centralized management across accounts

**Our cost:** ~$300–$350/month for a single-endpoint setup.

### The play here

Margins are tighter on this one. The value-add is our expertise in configuring and maintaining the rules — not the raw infrastructure cost. Bundle it with higher-margin services (DNS filtering, monitoring, SIEM) to make the overall package profitable.

---

## 9. Intrusion Detection / Prevention (IDS/IPS)

### What third parties sell

24/7 network monitoring, threat detection, active blocking, and incident response. Often bundled with SOC services.

### Typical market pricing

- Basic MSSP tier: **$500–$2,500/month**
- Premium with SOC: **$7,500–$20,000/month**
- Per-endpoint: **$50–$150/endpoint/month**

### How we do it on AWS

**Amazon GuardDuty + Network Firewall IPS rules**

- GuardDuty: $4/million CloudTrail events + $1/GB for first 500GB of VPC flow logs
- Network Firewall IPS: included in endpoint pricing
- Security Hub: consolidates findings

**Our cost:** ~$100–$400/month for a small environment.

### Why this works

GuardDuty is remarkably cheap for what it does — ML-based threat detection across your entire AWS environment. Pair it with Network Firewall IPS rules and you have a genuine intrusion detection and prevention capability at a fraction of MSSP pricing.

---

## 10. VPN Solutions

### What third parties sell

Site-to-site and remote access VPN setup, management, and monitoring.

### Typical market pricing

- VPN add-on: **$10–$20/user/month**
- Bundled into managed IT: **$70–$150/user/month**

### How we do it on AWS

**AWS Client VPN + Site-to-Site VPN**

- Client VPN endpoint: $0.10/hour (~$73/month per subnet)
- Per-connection: $0.05/hour (~$22/user/month at 8hrs/day usage)
- Site-to-Site: $0.05/hour (~$36.50/month)

**Our cost (25 users, typical business hours):** ~$620/month total.

### The play here

For light usage, AWS VPN is cost-effective. For heavier usage, consider running OpenVPN on an EC2 instance to cut costs further. The margin here comes from the management and support wrapper, not the infrastructure.

---

## 11. Endpoint Detection & Response (EDR)

### What third parties sell

Managed EDR with 24/7 SOC, threat hunting, incident response, and remediation.

### Typical market pricing

- EDR tool cost to MSP: **$3–$8/endpoint/month**
- Managed EDR with SOC: **$10–$20/endpoint/month**
- MSPs sell at: **$15–$30/endpoint/month**

### How we do it

**Important:** AWS does not have a native EDR for Windows/Mac workstations. GuardDuty Runtime Monitoring only covers EC2/ECS/EKS workloads.

**Best approach:** Resell a purpose-built EDR at wholesale pricing:

| Vendor | Our Cost | Sell At | Margin |
|---|---|---|---|
| CrowdStrike | $5–$15/endpoint | $20–$30/endpoint | 50–65% |
| SentinelOne | $5–$12/endpoint | $18–$25/endpoint | 50–65% |
| Huntress (MSP-focused) | $3–$6/endpoint | $12–$20/endpoint | 55–70% |
| Bitdefender | $3–$5/endpoint | $10–$18/endpoint | 55–70% |

### The play here

This isn't an AWS-native play, but it's still a high-margin service. Buy at MSP wholesale, add management and monitoring, and sell at 2–3x. Huntress is particularly good for MSP-style reselling.

---

## 12. Email Security

### What third parties sell

Anti-spam, anti-phishing, email encryption, DLP, and email continuity.

### Typical market pricing

- SpamTitan MSP cost: **$1.95–$3.74/user/month**
- Barracuda: **$6.70+/user/month**
- MSPs sell at: **$5–$15/user/month**

### How we do it

**Amazon SES** handles email sending/receiving at $0.10/1,000 emails, but it is **not** a full email security gateway.

**Best approach:** Same as EDR — resell a white-label product:

| Vendor | Our Cost | Sell At | Margin |
|---|---|---|---|
| SpamTitan | ~$2/user/mo | $5–$10/user/mo | 50–75% |
| Barracuda | ~$7/user/mo | $12–$18/user/mo | 40–60% |

Add AWS SES + Route 53 for SPF/DKIM/DMARC configuration (~$1–$5/month total) as part of the package.

---

## Recommended Service Bundles

### Starter — "Essential Security" ($500–$1,500/month)

For small businesses (10–25 users) who need the basics.

- DNS Filtering (Route 53 DNS Firewall)
- DDoS Protection (Shield Standard + WAF)
- Network Monitoring (CloudWatch)
- Backup (AWS Backup)
- Vulnerability Scanning (Inspector)

**Our cost:** ~$50–$200/month
**Margin:** 70–85%

### Professional — "Managed Security" ($2,500–$5,000/month)

For growing businesses (25–100 users) who need real protection.

Everything in Starter, plus:

- SIEM / Log Management (OpenSearch + CloudWatch)
- IDS/IPS (GuardDuty + Network Firewall)
- Managed Firewall (Network Firewall + WAF)
- EDR (resold Huntress or CrowdStrike)
- Email Security (resold SpamTitan)

**Our cost:** ~$500–$1,200/month
**Margin:** 60–80%

### Enterprise — "Full Security Operations" ($7,500–$15,000/month)

For regulated industries (healthcare, finance, legal) needing compliance.

Everything in Professional, plus:

- Compliance Monitoring (Security Hub + Config + Audit Manager)
- VPN Management (AWS Client VPN)
- Disaster Recovery (Elastic Disaster Recovery)
- Quarterly vulnerability assessments with written reports
- Incident response retainer

**Our cost:** ~$1,000–$2,500/month
**Margin:** 65–85%

---

## Market Context

- The managed security services market hit **$38.3 billion in 2025** and is projected to reach **$69.2 billion by 2030** (12.5% CAGR).
- **91% of MSPs** now offer some form of security services.
- **73% of organizations** rely on external providers for 24/7 security.
- Cybersecurity is the **most profitable segment for 38% of MSPs**.
- The average global data breach costs **$4.44 million** — making the ROI case easy for any prospect.

---

## Bottom Line

The biggest arbitrage opportunities are services where AWS gives us the tooling for nearly nothing and clients are used to paying thousands:

1. **DNS Filtering** — pennies on the dollar, sell to everyone
2. **DDoS Protection** — literally free, pure margin
3. **Vulnerability Scanning** — $15–$50/month vs. $500–$2,000/month market rate
4. **Compliance Monitoring** — $50–$200/month vs. $2,000–$10,000/month market rate
5. **SIEM** — $200–$600/month vs. $3,000–$10,000/month market rate

The services where margins are tighter (firewall, VPN) should be bundled with the high-margin ones so the overall package stays profitable. And for services where AWS has no native offering (EDR, email security), white-label reselling at 2–3x wholesale still gives us 50–70% gross margin.

The real differentiator isn't the tools — it's the expertise to configure, monitor, and respond. Build that once, templatize it, and deploy it across every client.
