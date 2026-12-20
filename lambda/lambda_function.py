import boto3
from datetime import datetime
from zoneinfo import ZoneInfo

ec2 = boto3.client("ec2")

IST = ZoneInfo("Asia/Kolkata")

# Employee shift timings (24-hour format)
EMPLOYEE_SCHEDULE = {
    "Employee1": [(18, 0)],
    "Employee2": [(6, 0), (22, 0)],
    "Employee3": [(13, 0), (22, 0)],
    "Employee4": [(9, 0)]
}

def lambda_handler(event, context):

    now = datetime.now(IST)

    # Monday to Friday only
    if now.weekday() >= 5:
        return {"message": "Weekend - no startup"}

    current_time = (now.hour, now.minute)

    employees = [
        employee
        for employee, shifts in EMPLOYEE_SCHEDULE.items()
        if current_time in shifts
    ]

    if not employees:
        return {
            "message": "No employee shift starts now",
            "current_time": now.strftime("%H:%M")
        }

    results = []

    for employee in employees:

        response = ec2.describe_instances(
            Filters=[
                {"Name": "tag:AutoSchedule",
                 "Values": ["Enabled"]},

                {"Name": "tag:Employee",
                 "Values": [employee]},

                {"Name": "instance-state-name",
                 "Values": ["stopped"]}
            ]
        )

        instance_ids = [
            instance["InstanceId"]
            for reservation in response["Reservations"]
            for instance in reservation["Instances"]
        ]

        if instance_ids:
            ec2.start_instances(
                InstanceIds=instance_ids
            )

        results.append({
            "employee": employee,
            "started_instances": instance_ids
        })

        print(f"{employee}: {instance_ids}")

    return {
        "status": "success",
        "results": results
    }
