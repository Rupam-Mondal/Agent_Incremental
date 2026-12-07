---
document_id: IT-SOP-2026-03
effective_date: 1 February 2026
owner: Technology Operations
title: IT Helpdesk Standard Operating Procedures
version: 1.0
---

# IT Helpdesk Standard Operating Procedures

**Company:** NovaTech Solutions Pvt Ltd\
**Document ID:** IT-SOP-2026-03\
**Version:** 1.0\
**Effective date:** 1 February 2026\
**Owner:** Technology Operations

## Purpose and scope

This document gives the NovaTech helpdesk a consistent method for
resolving common employee technology requests. It covers account access,
virtual private network (VPN) connectivity, email synchronisation,
laptop fulfilment, incident priority and escalation. It applies to
employees and approved contractors using company-managed devices and
services.

The helpdesk must verify the requester, record each action in the
ticketing system and avoid collecting passwords or other secrets. A
ticket should contain enough information for another technician to
continue the work without asking the user to repeat the full history.
The procedures below are operational guidance; security controls and
approved change processes take precedence where they impose stricter
requirements.

## 1. Password reset procedure

### 1.1 Verify the requester

1.  Ask for the employee's corporate username and the ticket or service
    request reference, if one already exists.
2.  Verify identity using the approved identity-verification workflow.
    Do not use personal trivia or information copied from an email
    signature as proof of identity.
3.  Confirm whether the issue affects one account or a wider
    authentication service. Check the service-status page before
    changing account settings.
4.  Record the verification method and outcome in the ticket. Never ask
    the employee to disclose their current password, one-time passcode
    or recovery code.

### 1.2 Perform the reset

Password resets are normally available through the self-service identity
portal. Guide the employee to the portal, ask them to follow the
recovery prompts and confirm that they can sign in with the new
credential. If self-service fails, the helpdesk may initiate the
approved reset workflow after verification.

**Exception:** Privileged administrator accounts require manual
verification by the Security Operations team before a reset is
authorised. Helpdesk staff must not bypass this control, even when the
request is marked urgent. Record the security approval reference in the
ticket before proceeding.

### 1.3 Validate and close

Ask the employee to sign in to the primary workstation and one required
business application. If multi-factor authentication prompts are
unexpected, stop and refer the case to Security Operations. Close the
ticket only after the employee confirms access or the documented
follow-up owner accepts the case. Use ticket category `IAM-PASSWORD`;
link repeated failures to the related incident.

## 2. VPN connection issues

### 2.1 Initial checks

1.  Confirm the employee is using a company-managed device and the
    approved VPN client.
2.  Ask whether the issue occurs on every network or only one network.
    Have the employee check basic internet access without the VPN.
3.  Confirm the device date and time are correct, the client is updated
    and the employee is using the current connection profile.
4.  Record the displayed message and client version. A common simulated
    error in the NovaTech training environment is `VPN-ERR-809`.

### 2.2 Troubleshooting

Ask the employee to disconnect, close the client and reconnect once. If
the client reports that the remote connection was not established, check
whether the VPN service is degraded and whether the account is enabled
for remote access. Do not ask the employee to disable endpoint
protection or install an unofficial VPN client.

If the error continues, collect the connection timestamp, network type,
device asset tag and relevant client logs. Remove passwords, tokens and
personal browsing information from any log excerpt before attaching it
to the ticket. Route certificate, device-compliance or repeated
authentication failures to the relevant specialist team.

**Exception:** Employees travelling to a restricted region must not
attempt repeated VPN workarounds or use an unapproved relay. The request
must be reviewed by Security Operations, even if the same error is
normally handled by the helpdesk.

### 2.3 Resolution criteria

The issue can be closed when the user establishes a secure connection
and can reach the required internal resource. If only one application
remains unavailable, create or link an application-access ticket rather
than repeatedly reinstalling the VPN client.

## 3. Email not syncing

### 3.1 Diagnose the scope

1.  Ask whether messages are missing on the desktop client, webmail or
    mobile device.
2.  Check the service-status dashboard and confirm that the mailbox is
    not over its storage limit.
3.  Confirm the device has internet access and that automatic date and
    time are enabled.
4.  Record the last successful sync time and the exact error. The
    training environment uses `MAIL-SYNC-12` for a simulated
    token-expiry condition.

### 3.2 Restore synchronisation

For a single-device issue, restart the mail client and confirm that the
account is still connected. If prompted, sign in through the company
identity page; never request that the user send a password to the
helpdesk. Check mailbox rules and focused/filtered views before
concluding that messages have disappeared.

For multiple affected users, check the mail-service status and create or
link a major incident. Do not remove a user's local mail profile until
data synchronisation and retention status have been checked.

**Exception:** If the mailbox may be compromised, stop routine
troubleshooting and notify Security Operations immediately. The security
team may require session revocation and evidence preservation before the
mailbox is reconfigured.

### 3.3 Confirm recovery

Ask the user to send a test message to an approved internal test mailbox
and confirm that a new message appears in the expected folders. Document
whether the fix was a token refresh, client restart, storage correction
or service restoration. Link related cases to the parent incident.

## 4. Laptop request and replacement

### 4.1 New laptop request

A manager submits a hardware request through the IT service catalogue.
The request must include the employee's department, role, work location,
required applications, business justification and requested date. The
manager confirms budget ownership before fulfilment begins. The helpdesk
checks standard device availability and the approved role-based
catalogue.

### 4.2 Replacement and fault assessment

For a damaged or unreliable laptop, create an incident and capture the
asset tag, symptoms, recent changes and any diagnostic result. If the
device is unsafe to use, overheating, physically damaged or suspected of
being compromised, instruct the employee to stop using it and arrange a
safe handover. Do not ask the employee to open the device or attempt
unauthorised repairs.

A replacement is issued after the support team confirms that repair is
unsuitable or would cause unreasonable business disruption.
**Exception:** A critical operational role may receive a temporary loan
device before the full replacement approval is completed, but the duty
manager must record the reason and accept responsibility for returning
or regularising the loan asset.

### 4.3 Handover and asset records

Before handover, IT applies the approved device image, security controls
and required software. The employee signs the asset acknowledgement and
confirms successful sign-in. The old device is returned to IT for secure
data handling; local files must not be copied to personal storage.
Update the asset register with the issue date, device identifier,
assigned user and return status.

## 5. Incident priority levels

The service desk assigns priority using business impact and urgency, not
the seniority of the requester. The initial priority may be revised when
new evidence becomes available. Response time means the target time for
a human acknowledgement and initial triage, not a guaranteed resolution
time.

  -------------------------------------------------------------------------
  Priority         Typical impact         Response target Handling
  ---------------- ---------------- --------------------- -----------------
  P1 - Critical    Company-wide                15 minutes Immediate
                   outage,                                incident lead;
                   suspected major                        continuous
                   security event,                        updates
                   or a critical                          
                   service                                
                   unavailable with                       
                   no workaround                          

  P2 - High        Multiple teams                  1 hour Specialist
                   blocked or a key                       assignment and
                   business                               frequent updates
                   function                               
                   severely                               
                   degraded                               

  P3 - Medium      Individual or         4 business hours Standard queue
                   small group                            and planned
                   affected, with a                       troubleshooting
                   workable                               
                   alternative                            

  P4 - Low         General                 1 business day Scheduled
                   question, minor                        handling
                   defect or                              
                   non-urgent                             
                   service request                        
  -------------------------------------------------------------------------

A ticket classified as `INC-P1` must be linked to the major-incident
record and the on-call incident lead notified. If a suspected security
event is involved, follow the security incident process in parallel. A
P1 label must not be used merely to obtain faster service for a routine
request.

## 6. Escalation matrix

  -----------------------------------------------------------------------
  Issue type        First owner       Escalation        Escalate when
                                      destination       
  ----------------- ----------------- ----------------- -----------------
  Password and      Helpdesk / IAM    Security          Privileged
  identity          queue             Operations        account,
                                                        suspicious
                                                        activity or
                                                        verification
                                                        concern

  VPN and network   Helpdesk /        Network           Repeated failure,
                    Network queue     Engineering       certificate issue
                                                        or broad outage

  Email and         Helpdesk /        Messaging         Multiple users
  collaboration     Messaging queue   Engineering       affected or
                                                        service-side
                                                        fault

  Laptop and        Endpoint Support  IT Asset Lead /   Device unsafe,
  endpoint                            Security          suspected
                                      Operations        compromise or
                                                        stock exception

  Major service     Incident lead     Technology        P1/P2 impact,
  incident                            Operations        missed update
                                      Manager           target or
                                                        cross-team
                                                        dependency
  -----------------------------------------------------------------------

### 6.1 Escalation handoff

The person escalating a ticket remains responsible for a complete
handoff until the receiving team acknowledges ownership. Include the
impact, urgency, affected users or services, troubleshooting already
completed, relevant timestamps, logs with secrets removed and the next
action requested. Add the receiving team's queue and acknowledgement
time to the ticket.

### 6.2 Communication and updates

For P1 incidents, the incident lead coordinates updates through the
approved incident channel and records key decisions. For P2 incidents,
the assigned owner provides updates at reasonable intervals agreed with
the incident lead. Lower-priority tickets should receive an update
whenever the status or expected completion date changes. Employees
should receive clear language rather than unexplained internal
diagnostic terms.

## Ticket quality checklist

Before resolving or escalating a ticket, confirm that it has a concise
title, correct category, impact and urgency, requester contact, device
or service details where relevant, verification notes, actions taken and
a clear next step. Attachments must be relevant and must not expose
passwords, access tokens, private keys or unrelated personal
information.

**Example diagnostic note:**

``` text
Ticket: NH-2026-01482
Category: VPN / Remote access
Error: VPN-ERR-809
Impact: One employee, remote access unavailable
Checks: Internet reachable; client version confirmed
Next action: Network Engineering to review sanitized client log
```

## Document maintenance

Technology Operations reviews this SOP every six months and after a
material change to identity, network, messaging or endpoint services.
Suggestions for improvement should be submitted through the IT
documentation request queue. The controlled repository copy is
authoritative; locally saved copies may be out of date.

**End of document --- IT-SOP-2026-03**
