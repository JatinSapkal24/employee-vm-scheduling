# Automated Employee VM Scheduling and Cost Optimization

An AWS project that starts and stops employee EC2 virtual machines automatically according to each employee's working shifts, so VMs do not run (and cost money) when nobody is working.

**Author:** Jatin Sapkal  
**Region:** Europe (Ireland) `eu-west-1`  
**Time zone used by all schedules:** Asia/Kolkata (IST)

---

## Problem

Companies give each employee their own VM, but employees work in different shifts. Some have two shifts a day and some shifts continue past midnight. If the VMs run 24/7, most of the running hours are wasted cost.

## Solution

- **Start:** one Lambda function, triggered by EventBridge Scheduler at shift start times, finds the right VM by its tags and starts it.
- **Stop:** four EventBridge Scheduler schedules (one per employee) call the EC2 `StopInstances` API directly at shift end. No extra code is needed.
- **Safety net:** CloudWatch alarms stop a VM that is running but idle (low CPU).
- **Tags:** every VM carries tags (`Employee`, `AutoSchedule`, `Schedule`), so the start Lambda needs no hard-coded instance IDs.

## Architecture

```
EventBridge Scheduler (Employee-VM-Trigger)
        |
        v
   AWS Lambda  --->  finds VMs by tags  --->  starts EC2 instance

EventBridge Scheduler (Stop-Employee1..4)
        |
        v
   EC2 StopInstances API  --->  stops the employee's EC2 instance

CloudWatch Alarms (idle-stop-employee-1..4)
        |
        v
   EC2 stop action when CPU stays below the limit
```

## AWS services used

| Service | Purpose |
|---|---|
| Amazon EC2 | Virtual machines for employees |
| AWS Lambda | Starts employee VMs according to their schedules |
| Amazon EventBridge Scheduler | Triggers the Lambda and stops the VMs at shift end |
| Amazon CloudWatch | Monitors CPU and stops idle VMs |
| AWS IAM | Roles and permissions between the services |

## Employee shifts (Monday to Friday)

| Employee | Working schedule | Hours/day |
|---|---|---|
| Employee 1 | 6 PM – 2 AM | 8 |
| Employee 2 | 6 AM – 9 AM and 10 PM – 2 AM | 7 |
| Employee 3 | 1 PM – 5 PM and 10 PM – 1 AM | 7 |
| Employee 4 | 9 AM – 5 PM | 8 |

## Implementation overview

1. **VPC and subnets:** create the network for the instances.
2. **EC2 instances and tags:** launch four `t3.micro` instances and add the tags `Name`, `Employee`, `AutoSchedule` and `Schedule`.
3. **IAM role for Lambda:** `Employee-VM-Lambda-Role` with permission to describe and start tagged instances.
4. **Lambda function:** `Employee-VM-Scheduler` (Python) reads the current time and starts the VMs whose shift begins now.
5. **Start schedule:** `Employee-VM-Trigger` runs the Lambda at 06:00, 09:00, 13:00, 18:00 and 22:00 IST.
6. **IAM role for stop schedules:** `EventBridgeEC2StopSchedulerRole` allows `ec2:StopInstances` only on instances tagged `AutoSchedule = Enabled`.
7. **Stop schedules:** `Stop-Employee1` to `Stop-Employee4` call `StopInstances` for their own VM.
8. **Idle alarms:** CloudWatch alarms `idle-stop-employee-1` to `4` stop a VM whose CPU stays at or below the limit (5%) for 6 periods of 5 minutes.
9. **Testing and verification:** auto start, auto stop and idle detection, with screenshots.

### Stop schedules

| Schedule | Cron (IST) | Stops |
|---|---|---|
| Stop-Employee1 | `cron(0 2 ? * MON-SAT *)` | Employee1 |
| Stop-Employee2 | `cron(0 2,9 ? * MON-SAT *)` | Employee2 |
| Stop-Employee3 | `cron(0 1,17 ? * MON-SAT *)` | Employee3 |
| Stop-Employee4 | `cron(0 17 ? * MON-FRI *)` | Employee4 |

> The idle alarm limit of this system is 5%. During testing it was lowered to 0.2% so that unused test instances would stay running. Set it back to 5% for normal use.

## Cost saving

Without automation the four VMs would run all day and night. With the schedule they run only during working hours, which is about **78% fewer running hours per week**, and weekends are fully off.

## Repository structure

```
employee-vm-scheduling/
├── README.md
├── lambda/
│   └── lambda_function.py
├── docs/
│   └── Automated_Employee_VM_Scheduling_Jatin_Sapkal.docx
└── screenshots/
```

## How to reproduce

1. Follow the steps in the project document in `docs/`.
2. Create the Lambda function and paste `lambda/lambda_function.py`.
3. Create the tags on your own instances. The start Lambda finds them by tag.
4. For each stop schedule, enter the instance ID of your own VM.

## Notes

- To change a shift, update the `Schedule` tag, the start-time list (`EMPLOYEE_SCHEDULE`) in the Lambda code, and that employee's stop cron expression.
- If a VM is replaced, edit its stop schedule and enter the new instance ID.
- To remove a VM from the system, change its `AutoSchedule` tag from `Enabled`.
- Do not commit AWS access keys. Consider hiding your AWS account ID and instance IDs in public screenshots.

## Future scope

- Notifications (for example with SNS) when a VM is started or stopped.
- Support for more employees and different time zones.
- A dashboard of running hours and cost.
