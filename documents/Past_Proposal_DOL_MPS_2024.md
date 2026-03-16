# TECHNICAL PROPOSAL
# Meridian Document Solutions
# Response to GSA Task Order RFQ-7400-MPS-2024
# Department of Labor — Managed Print Services
# Submitted: September 12, 2024

## Executive Summary

Meridian Document Solutions (Meridian) is pleased to submit this technical proposal in response to the Department of Labor's (DOL) requirement for Managed Print Services across its national office and six regional locations. Meridian brings over 18 years of experience delivering enterprise MPS programs to federal agencies, having successfully managed print environments for the Department of Veterans Affairs, Social Security Administration, and General Services Administration.

Our proposed solution consolidates DOL's current fleet of 1,400 devices down to approximately 950 optimized multifunction printers, delivering an estimated 32% reduction in total device count while improving user-to-device ratios and eliminating single-function devices that drive unnecessary cost and complexity.

Our approach is built on three pillars: security-first architecture, user-centric workflow design, and continuous optimization through data-driven fleet management.

## 1. Fleet Assessment and Optimization Methodology

### 1.1 Discovery and Baseline

Meridian's fleet assessment methodology begins with a comprehensive discovery phase. Our certified technicians deploy network discovery tools to identify every connected print device, including shadow IT printers that may not appear in existing asset inventories. This automated scan is supplemented by physical walk-throughs at each location to document device placement, user traffic patterns, and accessibility requirements.

For each device we capture:
- Make, model, age, and firmware version
- Monthly page volumes (monochrome and color)
- Current supply levels and historical supply consumption
- Network configuration and security posture
- Physical location and proximity to user workstations

### 1.2 Optimization Analysis

Our optimization engine analyzes the baseline data against industry benchmarks and federal best practices. Key metrics include:

- **User-to-device ratio:** We target 8:1 for general office environments, adjustable based on workflow requirements. The DOL current ratio of approximately 4:1 represents significant over-provisioning.
- **Device utilization:** Devices printing fewer than 500 pages per month are candidates for consolidation. In our DOL assessment, 38% of current devices fall below this threshold.
- **Color ratio:** We analyze color vs. monochrome output by department to right-size color-capable device placement. Departments with less than 5% color output are transitioned to monochrome-only devices with shared color access.
- **Walk distance:** No user should be more than 100 feet from a print device. Our floor plan analysis ensures consolidation doesn't create productivity bottlenecks.

### 1.3 Phased Deployment

Deployment follows a three-phase approach to minimize disruption:

**Phase 1 — Pilot (Weeks 1-4):** Deploy optimized fleet at DOL's smallest regional office. Validate configuration, train local IT staff, and gather user feedback.

**Phase 2 — Regional Rollout (Weeks 5-16):** Deploy to remaining regional offices in groups of two, incorporating lessons learned from the pilot.

**Phase 3 — National Office (Weeks 17-24):** Complete deployment at the national office, the largest and most complex location. This phasing allows the support team to scale up gradually.

## 2. Print Management Platform

### 2.1 Secure Print Release

Meridian deploys our SecurePrint platform for centralized print management. SecurePrint provides pull-printing functionality where print jobs are held in a secure server queue until the user authenticates at any enabled device on the network. This eliminates abandoned prints (which typically represent 15-20% of all print jobs) and ensures sensitive documents are never left unattended in output trays.

Authentication methods supported:
- **Badge tap:** Integration with existing HID proximity and smart card readers
- **PIN entry:** Four or six-digit user-configurable PIN
- **CAC/PIV:** Full Common Access Card and Personal Identity Verification support with certificate validation against the agency's OCSP responder
- **Mobile release:** Authenticated release via smartphone app for users away from their primary workstation

### 2.2 Usage Tracking and Reporting

The SecurePrint dashboard provides real-time visibility into print activity across the entire fleet:

- **User-level tracking:** Pages printed, copied, scanned, and faxed per user per month. Enables chargeback reporting by cost center.
- **Department rollups:** Aggregated usage by organizational unit with trend analysis and anomaly detection.
- **Device health:** Real-time status monitoring with predictive maintenance alerts. Supply levels are tracked automatically and toner shipments are triggered when levels reach 15% remaining.
- **Environmental impact:** Automatic calculation of paper saved through duplex enforcement, pages eliminated through pull-printing, and equivalent carbon reduction.

Monthly reports are generated automatically and distributed to designated HHS stakeholders. Quarterly Business Review (QBR) presentations include trend analysis, optimization recommendations, and SLA performance summaries.

### 2.3 Rules-Based Printing

SecurePrint enforces configurable print policies:
- Default duplex printing on all devices (estimated 25% paper reduction)
- Grayscale default for non-designated departments (color requires explicit selection)
- Page limit alerts for individual print jobs exceeding configurable thresholds
- Routing of large jobs (100+ pages) to high-volume production devices

## 3. Scan and Document Workflow

### 3.1 Scan Workflow Configuration

Meridian configures the following standard scan workflows on all MFP devices:

- **Scan to Email:** Documents scanned and delivered as PDF attachments to the user's email via the agency's SMTP relay. File size limits and recipient restrictions are configurable.
- **Scan to Network Folder:** One-touch scanning to departmental shared drives with configurable folder structures. Active Directory integration enables automatic routing to user home directories.
- **Scan to Cloud:** Integration with agency-approved cloud storage (SharePoint, OneDrive for Government) using OAuth 2.0 authentication.
- **Scan to Workflow:** Advanced routing based on barcode recognition, QR codes, or cover sheet identification. Used for high-volume intake processes such as HR onboarding documents or FOIA request processing.

### 3.2 OCR and Document Processing

All scan workflows include built-in OCR processing that converts scanned images into fully searchable PDF/A documents. Our OCR engine supports:
- 99.5% character accuracy on standard business documents
- Multi-language recognition (English, Spanish, French, Chinese, Vietnamese)
- Automatic page orientation correction and deskewing
- Blank page removal to reduce file sizes
- Metadata extraction and tagging based on document content

### 3.3 Encryption and Compliance

All scanned documents are encrypted using AES-256 encryption in transit and at rest. Scan data traverses the network exclusively over TLS 1.2+ connections. Temporary scan files stored on device hard drives are automatically purged after processing using a DOD 5220.22-M three-pass overwrite method.

## 4. Security Architecture

### 4.1 Device Hardening

Every deployed device undergoes our federal security hardening process before installation:

- Disable all unused ports and protocols (FTP, Telnet, SNMPv1/v2)
- Enable TLS 1.2+ for all network communications
- Configure 802.1X port-based authentication
- Enable full-disk AES-256 encryption on all internal storage
- Apply latest firmware with all known CVE patches resolved
- Configure SIEM integration for security event logging
- Disable USB ports where not required by workflow

### 4.2 NIST and FISMA Compliance

Our security architecture is designed to meet NIST SP 800-171 requirements and support the agency's FISMA compliance posture. Specific controls addressed include:

- **Access Control (AC):** CAC/PIV authentication enforces least-privilege access. Users only see their own print jobs. Administrative access requires multi-factor authentication.
- **Audit and Accountability (AU):** All device access, configuration changes, and print/scan activities are logged and forwarded to the agency's SIEM platform.
- **Configuration Management (CM):** Centralized device configuration management ensures consistent security baselines. Unauthorized configuration changes trigger immediate alerts.
- **Identification and Authentication (IA):** Integration with Active Directory and the agency's PKI infrastructure. Certificate-based authentication for all administrative functions.
- **System and Communications Protection (SC):** All data in transit is encrypted via TLS 1.2+. All data at rest on device hard drives is encrypted via AES-256.

### 4.3 STIG Compliance

Meridian provides a comprehensive Security Technical Implementation Guide (STIG) for all deployed device models. Our STIG documentation includes:
- Detailed configuration checklist for each device model
- Verification procedures for each security control
- Remediation steps for identified vulnerabilities
- Mapping to NIST SP 800-53 control families

## 5. Service Delivery Model

### 5.1 Staffing

Meridian's service delivery team for this contract includes:

- **Program Manager (1 FTE):** Single point of contact for all contract matters. Responsible for SLA performance, quarterly business reviews, and escalation management. Minimum 10 years federal MPS experience required.
- **Service Delivery Manager (1 FTE):** Oversees day-to-day operations, technician scheduling, and supply chain logistics.
- **On-Site Technicians (4 FTE):** Distributed across regions to meet response time SLAs. Each technician carries common replacement parts and toner supplies.
- **Help Desk (Shared):** Tier-1 phone and web support available Monday-Friday 7:00 AM to 7:00 PM Eastern. Average answer time under 60 seconds.
- **Solutions Architect (0.5 FTE):** Dedicated resource for workflow design, software configuration, and integration support.

### 5.2 Service Level Agreements

| Metric | Target | Measurement |
|--------|--------|-------------|
| Critical Device Response | 4 hours | Time from ticket creation to technician on-site |
| Standard Device Response | Next business day | Time from ticket creation to technician on-site |
| First-Call Resolution | 70% | Percentage of issues resolved on first contact |
| Device Uptime | 98.5% | Monthly per-location, excluding scheduled maintenance |
| Supply Replenishment | 48 hours | Time from automated alert to delivery on-site |
| Quarterly Business Review | Within 15 days of quarter end | Scheduled with agency stakeholders |

### 5.3 Continuous Improvement

Our continuous improvement methodology leverages fleet data to identify optimization opportunities on an ongoing basis:

- Monthly utilization analysis to identify underused or overused devices
- Quarterly workflow assessments to streamline scan and document processes
- Annual technology refresh recommendations aligned with manufacturer product roadmaps
- User satisfaction surveys conducted semi-annually with results presented at QBR

## 6. Past Performance

### 6.1 Department of Veterans Affairs — National MPS Program
- **Contract Value:** $14.2M over 5 years
- **Scope:** 3,800 devices across 47 VA medical centers and regional offices
- **Result:** Reduced fleet by 35%, achieved 99.1% uptime, and delivered $2.8M in annual cost savings
- **Reference:** James Morrison, Contracting Officer, james.morrison@va.gov

### 6.2 Social Security Administration — Regional Office Print Modernization
- **Contract Value:** $6.8M over 3 years
- **Scope:** 1,200 devices across 12 regional processing centers
- **Result:** Implemented CAC-authenticated secure print across all locations. Reduced abandoned prints by 94%. Achieved FISMA compliance certification.
- **Reference:** Linda Park, IT Director, linda.park@ssa.gov

### 6.3 General Services Administration — Headquarters MPS
- **Contract Value:** $3.1M over 3 years
- **Scope:** 600 devices across GSA headquarters campus (3 buildings)
- **Result:** Consolidated from 4 printer vendors to single-vendor solution. Deployed scan-to-SharePoint workflows that eliminated 120,000 annual paper filing actions.
- **Reference:** Robert Kim, Facilities Manager, robert.kim@gsa.gov

## 7. Transition and Risk Mitigation

### 7.1 Transition Plan

Our transition methodology is designed for zero-disruption cutover:

1. **Pre-deployment coordination (Weeks 1-2):** Meet with site contacts, validate floor plans, confirm network readiness
2. **Parallel operation (During deployment):** New devices installed alongside existing equipment. Users transition organically over a 5-day overlap period.
3. **Legacy removal (Post-transition):** Old devices are removed, data-wiped per NIST 800-88 guidelines, and recycled through our certified e-waste partner.
4. **Stabilization (30 days post-deployment):** Enhanced support staffing during stabilization period. Daily check-ins with site contacts.

### 7.2 Risk Register

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Network infrastructure unable to support new devices | Medium | High | Pre-deployment network assessment; coordinate with agency IT for switch port provisioning |
| User resistance to fleet consolidation | Medium | Medium | Change management communications; user training sessions; feedback mechanism |
| Supply chain delays for hardware | Low | High | Maintain 30-day buffer stock; pre-stage devices at regional warehouses |
| CAC/PIV reader compatibility issues | Low | Medium | Validate reader firmware against agency's card middleware prior to deployment |
| Data migration from legacy scan workflows | Medium | Medium | Document existing workflows during assessment; parallel operation during transition |
