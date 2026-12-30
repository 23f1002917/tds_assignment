# Instance token: FG-F40974A99F
import json
from ortools.sat.python import cp_model

def main():
    # 1. Setup Data
    jobs = [f"J{i}" for i in range(1, 19)]
    machines = [f"M{i}" for i in range(1, 7)]
    
    # Priority tier for each machine (lower number = higher priority)
    tier = {"M1": 1, "M2": 2, "M3": 3, "M4": 4, "M5": 5, "M6": 6}
    
    cost = {
        "J1":  {"M1": 12, "M2": 13, "M3": 2,  "M4": 8,  "M5": 12, "M6": 7},
        "J2":  {"M1": 10, "M2": 9,  "M3": 11, "M4": 7,  "M5": 2,  "M6": 9},
        "J3":  {"M1": 12, "M2": 7,  "M3": 13, "M4": 2,  "M5": 8,  "M6": 8},
        "J4":  {"M1": 1,  "M2": 9,  "M3": 12, "M4": 8,  "M5": 13, "M6": 13},
        "J5":  {"M1": 1,  "M2": 11, "M3": 12, "M4": 9,  "M5": 7,  "M6": 7},
        "J6":  {"M1": 10, "M2": 8,  "M3": 9,  "M4": 3,  "M5": 9,  "M6": 9},
        "J7":  {"M1": 2,  "M2": 7,  "M3": 13, "M4": 12, "M5": 10, "M6": 12},
        "J8":  {"M1": 12, "M2": 12, "M3": 9,  "M4": 10, "M5": 3,  "M6": 13},
        "J9":  {"M1": 8,  "M2": 12, "M3": 3,  "M4": 9,  "M5": 9,  "M6": 12},
        "J10": {"M1": 12, "M2": 11, "M3": 7,  "M4": 11, "M5": 8,  "M6": 2},
        "J11": {"M1": 11, "M2": 12, "M3": 10, "M4": 11, "M5": 1,  "M6": 10},
        "J12": {"M1": 12, "M2": 1,  "M3": 12, "M4": 7,  "M5": 7,  "M6": 13},
        "J13": {"M1": 12, "M2": 10, "M3": 1,  "M4": 9,  "M5": 8,  "M6": 10},
        "J14": {"M1": 13, "M2": 1,  "M3": 12, "M4": 9,  "M5": 7,  "M6": 10},
        "J15": {"M1": 8,  "M2": 1,  "M3": 10, "M4": 11, "M5": 9,  "M6": 2},
        "J16": {"M1": 8,  "M2": 1,  "M3": 9,  "M4": 13, "M5": 11, "M6": 9},
        "J17": {"M1": 8,  "M2": 1,  "M3": 12, "M4": 11, "M5": 7,  "M6": 9},
        "J18": {"M1": 10, "M2": 12, "M3": 11, "M4": 1,  "M5": 10, "M6": 8},
    }

    # RECONCILED Eligibility (Section B + Section G waiving Section F)
    # Note: J16 includes M2!
    eligibility = {
        "J1":  ["M1", "M3"],
        "J2":  ["M4", "M5"],
        "J3":  ["M3", "M4"],
        "J4":  ["M1", "M6"],
        "J5":  ["M1", "M3", "M5"],
        "J6":  ["M4", "M5"],
        "J7":  ["M1", "M6"],
        "J8":  ["M2", "M4", "M5", "M6"],
        "J9":  ["M2", "M3", "M5"],
        "J10": ["M1", "M3", "M4", "M6"],
        "J11": ["M2", "M5"],
        "J12": ["M2", "M3", "M4", "M5"],
        "J13": ["M2", "M3", "M6"],
        "J14": ["M2", "M3"],
        "J15": ["M2", "M3", "M6"],
        "J16": ["M2", "M3", "M5"], # <-- Fixed from Section G!
        "J17": ["M2", "M4", "M5"],
        "J18": ["M2", "M4", "M5"],
    }

    # Section C: Separations (cannot share a machine)
    conflicts = [
        ("J13", "J8"),
        ("J16", "J3"),
        ("J4", "J9"),
        ("J10", "J16"),
        ("J14", "J6"),
    ]

    # Section D: Precedence (first job must have a strictly LOWER tier number)
    precedence = [
        ("J6", "J11"),
        ("J17", "J2"),
        ("J4", "J15"),
        ("J16", "J8"),
    ]

    # 2. Build the CP-SAT Model
    model = cp_model.CpModel()

    # Decision variables: x[j, m] = 1 if job j is assigned to machine m, else 0
    x = {}
    for j in jobs:
        for m in machines:
            x[j, m] = model.NewBoolVar(f"x_{j}_{m}") # type: ignore

    # Rule 0: Every job is assigned to EXACTLY ONE machine
    for j in jobs:
        model.Add(sum(x[j, m] for m in machines) == 1) # type: ignore

    # Section A: Line capacity (no machine runs more than 4 jobs)
    for m in machines:
        model.Add(sum(x[j, m] for j in jobs) <= 4) # type: ignore

    # Section B + G: Clearances (ineligible machines are forced to 0)
    for j in jobs:
        for m in machines:
            if m not in eligibility[j]:
                model.Add(x[j, m] == 0) # type: ignore

    # Section C: Separations (conflicting jobs cannot both be 1 on the same machine)
    for j1, j2 in conflicts:
        for m in machines:
            model.Add(x[j1, m] + x[j2, m] <= 1) # type: ignore

    # Section D: Tier Precedence (tier of j1 < tier of j2)
    for j1, j2 in precedence:
        tier_j1 = sum(tier[m] * x[j1, m] for m in machines)
        tier_j2 = sum(tier[m] * x[j2, m] for m in machines)
        model.Add(tier_j1 < tier_j2) # type: ignore

    # Section E2: Exact staffing rule (M1 must run EXACTLY 3 jobs)
    model.Add(sum(x[j, "M1"] for j in jobs) == 3) # type: ignore

    # 3. Objective: Minimize total running cost
    total_cost = sum(cost[j][m] * x[j, m] for j in jobs for m in machines)
    model.Minimize(total_cost) # type: ignore

    # 4. Solve
    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        assignment = {}
        for j in jobs:
            for m in machines:
                if solver.Value(x[j, m]) == 1:
                    assignment[j] = m
        
        result = {
            "assignment": assignment,
            "objective": int(solver.ObjectiveValue()),
            "model_url": "REPLACE_WITH_YOUR_PUBLIC_RAW_URL"
        }
        print(json.dumps(result, indent=2))
    else:
        print("No feasible solution found.")

if __name__ == "__main__":
    main()
