"""Deterministic synthetic Indian B2B commerce, session, device, signal & prospect data generator.

Generates:
  1. scripts/synthetic_b2b_bundle.json
  2. apps/api/app/ingestion/samples/synthetic_b2b_bundle.json
  3. evals/fixtures/er_address_ip_gold.json

Uses fixed seed random.Random(20261229) for 100% reproducible outputs.
All statutory GSTINs include valid Mod-36 check digits.
All IPs use RFC 5737 documentation space (203.0.113.0/24, 198.51.100.0/24, 192.0.2.0/24).
"""
from __future__ import annotations

import hashlib
import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_OUT = ROOT / "scripts" / "synthetic_b2b_bundle.json"
API_SAMPLE_OUT = ROOT / "apps" / "api" / "app" / "ingestion" / "samples" / "synthetic_b2b_bundle.json"
ER_GOLD_OUT = ROOT / "evals" / "fixtures" / "er_address_ip_gold.json"

_GSTIN_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SHARED_NAT_IP = "203.0.113.42"
SHARED_ESTATE_PIN = "560058"
TENANT_ID = "tenant-demo"
REFERENCE_NOW = datetime(2026, 12, 29, 9, 0, 0, tzinfo=UTC)


def compute_gstin_check_digit(prefix14: str) -> str:
    total = 0
    for idx, ch in enumerate(prefix14.upper()):
        code = _GSTIN_ALPHABET.find(ch)
        factor = 2 if idx % 2 == 1 else 1
        prod = code * factor
        total += (prod // 36) + (prod % 36)
    return _GSTIN_ALPHABET[(36 - (total % 36)) % 36]


def make_gstin(state_code: str, pan: str, entity_num: str = "1") -> str:
    prefix = f"{state_code}{pan}{entity_num}Z"
    return f"{prefix}{compute_gstin_check_digit(prefix)}"


def sha8(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]


HUBS: list[dict[str, str]] = [
    {"city": "Bengaluru", "district": "Bengaluru Urban", "state": "Karnataka", "stateCode": "29", "pin": "560058", "territory": "KA-BLR", "street": "Peenya Industrial Area Phase 3"},
    {"city": "Pune", "district": "Pune", "state": "Maharashtra", "stateCode": "27", "pin": "411026", "territory": "MH-27", "street": "Bhosari MIDC Sector 7"},
    {"city": "Chennai", "district": "Chennai", "state": "Tamil Nadu", "stateCode": "33", "pin": "600032", "territory": "TN-33", "street": "Guindy Industrial Estate"},
    {"city": "Hosur", "district": "Krishnagiri", "state": "Tamil Nadu", "stateCode": "33", "pin": "635109", "territory": "TN-33", "street": "SIPCOT Phase I"},
    {"city": "Coimbatore", "district": "Coimbatore", "state": "Tamil Nadu", "stateCode": "33", "pin": "641018", "territory": "TN-33", "street": "Peelamedu Avinashi Road"},
    {"city": "Ahmedabad", "district": "Ahmedabad", "state": "Gujarat", "stateCode": "24", "pin": "382445", "territory": "GJ-24", "street": "Vatva GIDC Phase IV"},
    {"city": "Vadodara", "district": "Vadodara", "state": "Gujarat", "stateCode": "24", "pin": "390010", "territory": "GJ-24", "street": "Makarpura GIDC Estate"},
    {"city": "Hyderabad", "district": "Medchal-Malkajgiri", "state": "Telangana", "stateCode": "36", "pin": "500072", "territory": "TS-36", "street": "Balanagar Kukatpally Tech Park"},
    {"city": "Noida", "district": "Gautam Buddha Nagar", "state": "Uttar Pradesh", "stateCode": "09", "pin": "201301", "territory": "DL-NCR", "street": "Sector 63 Electronics Zone"},
]

CATALOG: list[dict[str, Any]] = [
    {"sku": "SRV-48V-2KW", "name": "48V BLDC Servo Drive 2kW", "category": "Servo Drives", "hsnCode": "8501", "price": 24500.0},
    {"sku": "SRV-72V-5KW", "name": "72V High-Torque Servo Drive 5kW", "category": "Servo Drives", "hsnCode": "8501", "price": 48000.0},
    {"sku": "PLC-CPU-S7", "name": "Modular Industrial PLC CPU", "category": "PLC & Automation", "hsnCode": "8537", "price": 36000.0},
    {"sku": "PLC-IO-16DI", "name": "16-Channel Digital I/O Module", "category": "PLC & Automation", "hsnCode": "8537", "price": 8400.0},
    {"sku": "BMS-16S-CAN", "name": "16S Lithium BMS Controller CAN", "category": "BMS & Power Electronics", "hsnCode": "8504", "price": 19500.0},
    {"sku": "PWR-DCDC-1KW", "name": "Isolated DC-DC Converter 1kW", "category": "BMS & Power Electronics", "hsnCode": "8504", "price": 14200.0},
    {"sku": "SNS-LIDAR-2D", "name": "2D Safety LiDAR Scanner", "category": "Industrial Sensors", "hsnCode": "9031", "price": 62000.0},
    {"sku": "SNS-ENC-OPT", "name": "Optical Rotary Encoder 4096 PPR", "category": "Industrial Sensors", "hsnCode": "9031", "price": 6800.0},
    {"sku": "ACT-LIN-400", "name": "Ball-Screw Linear Actuator 400mm", "category": "Linear Actuators", "hsnCode": "8483", "price": 28500.0},
    {"sku": "ACT-GEAR-10", "name": "Planetary Gearbox 10:1 Low-Backlash", "category": "Linear Actuators", "hsnCode": "8483", "price": 18200.0},
    {"sku": "SAF-RLY-24V", "name": "Dual-Channel Safety Relay 24V", "category": "Safety Relays", "hsnCode": "8536", "price": 5400.0},
    {"sku": "SAF-ESTOP-IP67", "name": "IP67 E-Stop Pendant Switch", "category": "Safety Relays", "hsnCode": "8536", "price": 3200.0},
]

CUSTOMER_SPECS: list[dict[str, Any]] = [
    {"id": "bajaj-precision-robotics", "name": "Bajaj Precision Robotics Pvt. Ltd.", "typo": "Bajaj Precision Drv Pvt", "group": "Bajaj Engineering Holdings", "pan": "AABCB4821K", "cin": "U29100PN2018PTC176420", "domain": "bajajrobotics.in", "phone": "+919822011223", "industry": "Industrial Automation & Cobots", "owner": "Rohan Deshmukh", "hub": 1, "cats": ["Servo Drives", "PLC & Automation", "Safety Relays"], "fire": True, "contact": ("Suresh Kulkarni", "VP Manufacturing & Automation", "s.kulkarni@bajajrobotics.in")},
    {"id": "kavach-ev-powertrains", "name": "Kavach EV Powertrains Pvt. Ltd.", "typo": "Kavach EV Powrtrn", "group": "Kavach Mobility Group", "pan": "AADCK7192M", "cin": "U34100TN2020PTC138810", "domain": "kavachev.in", "phone": "+919840122334", "industry": "EV Powertrain & Robotics", "owner": "Ananya Iyer", "hub": 3, "cats": ["BMS & Power Electronics", "Servo Drives"], "fire": False, "contact": ("Vikram Menon", "Head of Power Electronics", "v.menon@kavachev.in")},
    {"id": "apex-robotics-blr", "name": "Apex Robotics & Drives Pvt. Ltd.", "typo": "Apex Robotix Pvt", "group": "Apex Automation Group", "pan": "AAECA1024B", "cin": "U29253KA2019PTC125410", "domain": "apexrobotics.in", "phone": "+919845033445", "industry": "Robotics & Autonomous Systems", "owner": "Meera Nair", "hub": 0, "cats": ["Servo Drives", "Industrial Sensors", "Linear Actuators"], "fire": False, "contact": ("Rahul Sharma", "Director Controls Engineering", "r.sharma@apexrobotics.in")},
    {"id": "deccan-motion-systems", "name": "Deccan Motion Systems Pvt. Ltd.", "typo": "Deccan Motion Sys", "group": "Deccan Industrial Group", "pan": "AABCD3345F", "cin": "U31100PN2016PTC164220", "domain": "deccanmotion.in", "phone": "+919822544556", "industry": "CNC & Factory Automation", "owner": "Rohan Deshmukh", "hub": 1, "cats": ["Linear Actuators", "PLC & Automation"], "fire": False, "contact": ("Prakash Joshi", "Plant Engineering Lead", "p.joshi@deccanmotion.in")},
    {"id": "sahyadri-defence-controls", "name": "Sahyadri Defence Controls Ltd.", "typo": "Sahyadri Def Ctrl", "group": "Sahyadri Defence Group", "pan": "AAACS7712H", "cin": "L35300PN2010PLC139911", "domain": "sahyadridefence.in", "phone": "+919823055667", "industry": "Aerospace & Defence Electronics", "owner": "Rohan Deshmukh", "hub": 1, "cats": ["Industrial Sensors", "Safety Relays", "BMS & Power Electronics"], "fire": False, "contact": ("Col. Rajesh Verma", "VP Programs", "r.verma@sahyadridefence.in")},
    {"id": "coromandel-ev-labs", "name": "Coromandel EV Traction Pvt. Ltd.", "typo": "Coromandel EV Trac", "group": "Coromandel Mobility", "pan": "AABCC5598J", "cin": "U34300TN2021PTC142980", "domain": "coromandelev.in", "phone": "+919840966778", "industry": "EV Powertrain & Battery Systems", "owner": "Ananya Iyer", "hub": 2, "cats": ["BMS & Power Electronics", "Safety Relays"], "fire": False, "contact": ("Karthik Subramanian", "Chief Battery Architect", "k.subramanian@coromandelev.in")},
    {"id": "nilgiri-textile-automation", "name": "Nilgiri Textile Automation Pvt. Ltd.", "typo": "Nilgiri Text Auto", "group": "Nilgiri Engineering", "pan": "AAACN4419L", "cin": "U29268TZ2015PTC021455", "domain": "nilgiriauto.in", "phone": "+919842277889", "industry": "Industrial Automation & Machinery", "owner": "Ananya Iyer", "hub": 4, "cats": ["Servo Drives", "PLC & Automation"], "fire": False, "contact": ("Senthil Kumar", "General Manager Operations", "s.kumar@nilgiriauto.in")},
    {"id": "sabarmati-smart-grid", "name": "Sabarmati Smart Grid Electronics Pvt. Ltd.", "typo": "Sabarmati Grid Elec", "group": "Sabarmati Power Holdings", "pan": "AAACS8810P", "cin": "U31900GJ2017PTC098221", "domain": "sabarmatigrid.in", "phone": "+919825088990", "industry": "Power Electronics & Grid Automation", "owner": "Dev Patel", "hub": 5, "cats": ["BMS & Power Electronics", "PLC & Automation"], "fire": False, "contact": ("Nikhil Mehta", "Head of Substation Systems", "n.mehta@sabarmatigrid.in")},
    {"id": "makarpura-packaging-mech", "name": "Makarpura Packaging Robotics Pvt. Ltd.", "typo": "Makarpura Pack Rob", "group": "Makarpura Mech Works", "pan": "AABCM6623N", "cin": "U29199GJ2018PTC103312", "domain": "makarpurapack.in", "phone": "+919824099001", "industry": "Packaging & Robotics", "owner": "Dev Patel", "hub": 6, "cats": ["Linear Actuators", "Servo Drives", "Safety Relays"], "fire": False, "contact": ("Harsh Trivedi", "Engineering Manager", "h.trivedi@makarpurapack.in")},
    {"id": "telangana-aero-actuators", "name": "Telangana Aero Actuators Pvt. Ltd.", "typo": "TG Aero Actuators", "group": "Deccan Aerospace Ventures", "pan": "AAACT9934R", "cin": "U35303TG2019PTC131122", "domain": "tgaero.in", "phone": "+919849011234", "industry": "Aerospace & Precision Motion", "owner": "Meera Nair", "hub": 7, "cats": ["Linear Actuators", "Industrial Sensors"], "fire": False, "contact": ("Srinivas Rao", "VP Avionics & Actuation", "s.rao@tgaero.in")},
    {"id": "noida-agv-systems", "name": "Yamuna AGV Systems Pvt. Ltd.", "typo": "Yamuna AGV Sys", "group": "NCR Logistics Automation", "pan": "AAACY2214Q", "cin": "U29248UP2020PTC129440", "domain": "yamunaagv.in", "phone": "+919810122345", "industry": "Warehouse Robotics & AGV", "owner": "Priya Kapoor", "hub": 8, "cats": ["Industrial Sensors", "Servo Drives", "BMS & Power Electronics"], "fire": False, "contact": ("Amit Bansal", "Head of Fleet Hardware", "a.bansal@yamunaagv.in")},
    {"id": "peenya-cnc-spindles", "name": "Peenya CNC Spindles LLP", "typo": "Peenya CNC Spndl", "group": "Peenya Precision Group", "pan": "AAAFP1182C", "cin": "AAB-4491", "domain": "peenyacnc.in", "phone": "+919845133456", "industry": "CNC & Machine Tools", "owner": "Meera Nair", "hub": 0, "cats": ["Servo Drives", "Linear Actuators"], "fire": False, "contact": ("Ramesh Hegde", "Managing Partner", "r.hegde@peenyacnc.in")},
    {"id": "kaveri-solar-inverters", "name": "Kaveri Solar Inverters Pvt. Ltd.", "typo": "Kaveri Solar Inv", "group": "Kaveri Clean Energy", "pan": "AABCK3918D", "cin": "U40106KA2017PTC104882", "domain": "kaverisolar.in", "phone": "+919845644567", "industry": "Power Electronics & Renewables", "owner": "Meera Nair", "hub": 0, "cats": ["BMS & Power Electronics", "Safety Relays"], "fire": False, "contact": ("Deepa Krishnan", "Lead Power Systems Engineer", "d.krishnan@kaverisolar.in")},
    {"id": "hosur-battery-modules", "name": "Vellore Cell & Module Tech Pvt. Ltd.", "typo": "Vellore Cell Tech", "group": "Kavach Mobility Group", "pan": "AADCV8421E", "cin": "U31400TN2022PTC150091", "domain": "vellorecell.in", "phone": "+919840555678", "industry": "EV Powertrain & Battery Systems", "owner": "Ananya Iyer", "hub": 3, "cats": ["BMS & Power Electronics", "Industrial Sensors"], "fire": False, "contact": ("Arjun Narayanan", "Head of Pack Engineering", "a.narayanan@vellorecell.in")},
    {"id": "vatva-chemical-valves", "name": "Vatva Process Controls Pvt. Ltd.", "typo": "Vatva Proc Ctrl", "group": "Gujarat Process Group", "pan": "AABCV7320F", "cin": "U29120GJ2014PTC080412", "domain": "vatvacontrols.in", "phone": "+919825866789", "industry": "Process Automation & Safety", "owner": "Dev Patel", "hub": 5, "cats": ["PLC & Automation", "Safety Relays"], "fire": False, "contact": ("Jignesh Shah", "Automation Lead", "j.shah@vatvacontrols.in")},
    {"id": "guindy-medical-devices", "name": "Guindy MedTech Robotics Pvt. Ltd.", "typo": "Guindy MedTech Rob", "group": "South MedTech Holdings", "pan": "AABCG9012G", "cin": "U33110TN2020PTC139112", "domain": "guindymedtech.in", "phone": "+919840377890", "industry": "Medical Devices & Precision Robotics", "owner": "Ananya Iyer", "hub": 2, "cats": ["Linear Actuators", "Industrial Sensors", "Safety Relays"], "fire": False, "contact": ("Dr. Lavanya Sundar", "VP Mechatronics", "l.sundar@guindymedtech.in")},
    {"id": "hyderabad-pharma-auto", "name": "Secunderabad Pharma Automation Pvt. Ltd.", "typo": "Secbad Pharma Auto", "group": "Deccan Life Sciences", "pan": "AAACS1982K", "cin": "U29299TG2016PTC110221", "domain": "secpharmaauto.in", "phone": "+919848088901", "industry": "Pharma Packaging & PLC Automation", "owner": "Meera Nair", "hub": 7, "cats": ["PLC & Automation", "Linear Actuators"], "fire": False, "contact": ("Venkat Reddy", "Director Plant Engineering", "v.reddy@secpharmaauto.in")},
    {"id": "covai-pump-drives", "name": "Siruvani Pump & Drive Works Pvt. Ltd.", "typo": "Siruvani Pump Drv", "group": "Nilgiri Engineering", "pan": "AABCS6129M", "cin": "U29110TZ2013PTC019881", "domain": "siruvanipumps.in", "phone": "+919842599012", "industry": "Industrial Pumps & Drives", "owner": "Ananya Iyer", "hub": 4, "cats": ["Servo Drives", "Safety Relays"], "fire": False, "contact": ("Murugan Velu", "Head of Electrical Design", "m.velu@siruvanipumps.in")},
    {"id": "ncr-ev-charging", "name": "Indraprastha EV Chargers Pvt. Ltd.", "typo": "Indraprastha EV Chg", "group": "NCR Clean Mobility", "pan": "AAACI7741N", "cin": "U31109UP2021PTC148002", "domain": "iprachaargers.in", "phone": "+919811211345", "industry": "EV Charging & Power Electronics", "owner": "Priya Kapoor", "hub": 8, "cats": ["BMS & Power Electronics", "PLC & Automation", "Safety Relays"], "fire": False, "contact": ("Gaurav Malhotra", "CTO Power Systems", "g.malhotra@iprachaargers.in")},
    {"id": "baroda-crane-controls", "name": "Gaikwad Crane Controls Pvt. Ltd.", "typo": "Gaikwad Crane Ctrl", "group": "Makarpura Mech Works", "pan": "AABCG5118P", "cin": "U29150GJ2012PTC071190", "domain": "gaikwadcranes.in", "phone": "+919824922456", "industry": "Heavy Material Handling & Safety", "owner": "Dev Patel", "hub": 6, "cats": ["Safety Relays", "PLC & Automation", "Servo Drives"], "fire": False, "contact": ("Rakesh Desai", "GM Controls", "r.desai@gaikwadcranes.in")},
]

PROSPECT_SPECS: list[dict[str, Any]] = [
    {"id": "prospect-trident-agv", "name": "Trident Autonomous Robotics Pvt. Ltd.", "pan": "AAACT4101A", "cin": "U29300KA2023PTC171001", "industry": "Warehouse Robotics & AGV", "hub": 0, "cats": ["Servo Drives", "Industrial Sensors", "BMS & Power Electronics"], "hsn": ["8501", "9031", "8504"]},
    {"id": "prospect-vayu-drones", "name": "Vayu Aero Propulsion Pvt. Ltd.", "pan": "AAACV4102B", "cin": "U35300TG2022PTC162002", "industry": "Aerospace & Precision Motion", "hub": 7, "cats": ["Servo Drives", "Industrial Sensors"], "hsn": ["8501", "9031"]},
    {"id": "prospect-surya-ev-trucks", "name": "Surya Commercial EV Pvt. Ltd.", "pan": "AAACS4103C", "cin": "U34100PN2023PTC218003", "industry": "EV Powertrain & Robotics", "hub": 1, "cats": ["BMS & Power Electronics", "Servo Drives", "Safety Relays"], "hsn": ["8504", "8501", "8536"]},
    {"id": "prospect-marina-cobots", "name": "Marina Cobot Systems Pvt. Ltd.", "pan": "AAACM4104D", "cin": "U29299TN2023PTC159004", "industry": "Industrial Automation & Cobots", "hub": 2, "cats": ["Linear Actuators", "Servo Drives", "Safety Relays"], "hsn": ["8483", "8501", "8536"]},
    {"id": "prospect-girnar-battery", "name": "Girnar Grid Storage Pvt. Ltd.", "pan": "AAACG4105E", "cin": "U40100GJ2022PTC134005", "industry": "Power Electronics & Battery Systems", "hub": 5, "cats": ["BMS & Power Electronics", "PLC & Automation"], "hsn": ["8504", "8537"]},
    {"id": "prospect-kovai-loom-bot", "name": "Kovai Smart Loom Automation Pvt. Ltd.", "pan": "AAACK4106F", "cin": "U29261TZ2021PTC037006", "industry": "Industrial Automation & Machinery", "hub": 4, "cats": ["Servo Drives", "PLC & Automation"], "hsn": ["8501", "8537"]},
    {"id": "prospect-krishnagiri-e2w", "name": "KRS Electric Mobility Pvt. Ltd.", "pan": "AAACK4107G", "cin": "U34300TN2023PTC161007", "industry": "EV Powertrain & Battery Systems", "hub": 3, "cats": ["BMS & Power Electronics", "Industrial Sensors"], "hsn": ["8504", "9031"]},
    {"id": "prospect-narmada-cnc", "name": "Narmada Five-Axis Machines Pvt. Ltd.", "pan": "AAACN4108H", "cin": "U29220GJ2020PTC115008", "industry": "CNC & Factory Automation", "hub": 6, "cats": ["Linear Actuators", "Servo Drives", "PLC & Automation"], "hsn": ["8483", "8501", "8537"]},
    {"id": "prospect-aravalli-medbot", "name": "Aravalli Surgical Robotics Pvt. Ltd.", "pan": "AAACA4109J", "cin": "U33100UP2023PTC181009", "industry": "Medical Devices & Precision Robotics", "hub": 8, "cats": ["Linear Actuators", "Industrial Sensors", "Safety Relays"], "hsn": ["8483", "9031", "8536"]},
    {"id": "prospect-malabar-intralog", "name": "Zamorin Intralogistics Tech Pvt. Ltd.", "pan": "AAACZ4110K", "cin": "U29240KA2022PTC166010", "industry": "Packaging & Robotics", "hub": 0, "cats": ["Industrial Sensors", "Linear Actuators", "PLC & Automation"], "hsn": ["9031", "8483", "8537"]},
]

USER_AGENTS = [
    ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36", "desktop", "desktop"),
    ("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) AppleWebKit/605.1.15 Version/18.1 Safari/605.1.15", "desktop", "desktop"),
    ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/131.0.0.0 Mobile Safari/537.36", "mobile", "mobile"),
    ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1", "mobile", "mobile"),
    ("Mozilla/5.0 (iPad; CPU OS 18_1 like Mac OS X) AppleWebKit/605.1.15 Version/18.1 Safari/604.1", "tablet", "mobile"),
]

SEARCH_TERMS = [
    "48V servo drive thermal derating",
    "CANopen BMS 16S pricing India",
    "2D safety lidar IP65",
    "ball screw linear actuator 400mm lead time",
    "PLC digital IO module DIN rail",
    "dual channel safety relay IEC 62061",
    "planetary gearbox low backlash 10:1",
    "isolated DC-DC converter EV pack",
]


def _make_address(hub: dict[str, str], plot_no: int, kind: str) -> dict[str, str]:
    return {
        "street": f"Plot {plot_no}, {hub['street']}",
        "city": hub["city"],
        "district": hub["district"],
        "state": hub["state"],
        "stateCode": hub["stateCode"],
        "pinCode": hub["pin"],
        "addressKind": kind,
    }


def _iso_day(days_ago: int) -> str:
    return (REFERENCE_NOW - timedelta(days=days_ago)).date().isoformat()


def _iso_ts(days_ago: int, hour: int = 10, minute: int = 15) -> str:
    dt = (REFERENCE_NOW - timedelta(days=days_ago)).replace(hour=hour, minute=minute, second=0, microsecond=0)
    return dt.isoformat().replace("+00:00", "Z")


def build_bundle() -> tuple[dict[str, Any], dict[str, Any]]:
    rng = random.Random(20261229)

    accounts: list[dict[str, Any]] = []
    orders_all: list[dict[str, Any]] = []
    sessions_all: list[dict[str, Any]] = []
    devices_all: list[dict[str, Any]] = []
    external_signals_all: list[dict[str, Any]] = []

    order_seq = 1
    session_seq = 1
    device_seq = 1
    signal_seq = 1

    # Assign 3 unrelated companies to the shared NAT IP to prove supernode guard
    shared_nat_indices = {2, 11, 12}

    for idx, spec in enumerate(CUSTOMER_SPECS):
        hub = HUBS[spec["hub"]]
        ship_hub = HUBS[(spec["hub"] + 1) % len(HUBS)] if idx % 3 == 0 else hub
        gstin = make_gstin(hub["stateCode"], spec["pan"], "1")
        bill_addr = _make_address(hub, 10 + idx * 3, "billing")
        ship_addr = _make_address(ship_hub, 40 + idx * 2, "shipping")
        if ship_hub["pin"] == hub["pin"]:
            ship_addr["street"] = f"Unit B-{idx + 1}, {hub['street']}"

        acc_orders: list[dict[str, Any]] = []
        acc_cats = set(spec["cats"])
        cat_items = [p for p in CATALOG if p["category"] in acc_cats] or CATALOG[:3]

        # 6 orders per account = 120 itemized orders total
        for oi in range(6):
            days_ago = rng.randint(6, 340) if oi < 5 else rng.randint(5, 35)
            odate = _iso_day(days_ago)
            ing_ts = _iso_ts(max(0, days_ago - 1), 9, 30)
            year = odate[:4]
            ord_code = f"ORD-{year}-{order_seq:04d}"
            n_lines = rng.randint(1, 4)
            chosen_prods = rng.sample(cat_items, k=min(n_lines, len(cat_items)))
            if len(chosen_prods) < n_lines:
                extra = rng.sample([p for p in CATALOG if p not in chosen_prods], k=n_lines - len(chosen_prods))
                chosen_prods.extend(extra)
            line_items = []
            total_inr = 0.0
            for p in chosen_prods:
                qty = rng.randint(2, 40)
                line_val = round(qty * float(p["price"]), 2)
                total_inr += line_val
                line_items.append(
                    {
                        "sku": p["sku"],
                        "productName": p["name"],
                        "productCategory": p["category"],
                        "hsnCode": p["hsnCode"],
                        "quantity": qty,
                        "unitPriceInr": p["price"],
                        "lineValueInr": line_val,
                    }
                )
            prov_id = f"prov-{spec['id']}-ord-{order_seq}"
            ord_rec = {
                "id": f"ord-{order_seq:04d}",
                "orderId": ord_code,
                "orderDate": odate,
                "invoiceGstin": gstin,
                "billingAddress": bill_addr,
                "shippingAddress": ship_addr if oi % 2 == 0 else bill_addr,
                "lineItems": line_items,
                "totalValueInr": round(total_inr, 2),
                "validFrom": odate,
                "validUntil": None,
                "ingestedAt": ing_ts,
                "invalidatedAt": None,
                "provenanceId": prov_id,
                "epistemic": "OBSERVED_FACT",
            }
            acc_orders.append(ord_rec)
            orders_all.append({**ord_rec, "accountId": spec["id"]})
            order_seq += 1

        # 3 device records per account = 60 records total
        acc_devices: list[dict[str, Any]] = []
        cname, crole, cemail = spec["contact"]
        for di in range(3):
            ua, dev_type, platform = USER_AGENTS[(idx + di) % len(USER_AGENTS)]
            dev_id = f"dev-{spec['id'][:8]}-{device_seq:03d}"
            # Deliberate real-world messiness
            if idx in shared_nat_indices and di == 0:
                ip = SHARED_NAT_IP
            else:
                ip = f"198.51.100.{10 + ((idx * 3 + di) % 230)}"
            omit_gstin = (device_seq % 4 == 0)  # ~25% omitted GSTIN
            if di == 1 and idx % 2 == 0:
                em = f"{cname.split()[0].lower()}.{spec['id'].split('-')[0]}@gmail.com"
                em_dom = "gmail.com"
            elif di == 2 and idx % 3 == 0:
                em = f"purchase@{spec['domain']}"
                em_dom = spec["domain"]
            else:
                em = cemail if di == 0 else f"eng{di}@{spec['domain']}"
                em_dom = spec["domain"]
            typed_name = spec["typo"] if di == 1 else spec["name"]
            seen_ts = _iso_ts(rng.randint(1, 75), 11 + di, 20)
            dev_rec = {
                "id": f"devrec-{device_seq:03d}",
                "deviceId": dev_id,
                "typedCompanyName": typed_name,
                "contactId": f"stk-{spec['id'][:6]}-{di + 1}",
                "contactName": cname if di == 0 else f"{spec['name'].split()[0]} Engineer {di + 1}",
                "email": em,
                "emailDomain": em_dom,
                "phone": spec["phone"],
                "gstin": None if omit_gstin else gstin,
                "ipAddress": ip,
                "deviceType": dev_type,
                "userAgent": ua,
                "platform": platform,
                "lastSeenAt": seen_ts,
                "erased": False,
                "purposeMeta": {
                    "purpose": "web_analytics_and_lead_attribution",
                    "lawfulBasis": "legitimate_interest",
                    "retentionUntil": "2027-12-29",
                    "collectedAt": seen_ts,
                },
                "provenanceId": f"prov-{spec['id']}-dev-{device_seq}",
            }
            acc_devices.append(dev_rec)
            devices_all.append({**dev_rec, "accountId": spec["id"]})
            device_seq += 1

        # 10 web sessions per account = 200 sessions total
        acc_sessions: list[dict[str, Any]] = []
        for si in range(10):
            days_ago = rng.randint(1, 80) if si < 7 else rng.randint(91, 150)
            started = _iso_ts(days_ago, 10 + (si % 8), rng.randint(0, 55))
            dur = rng.randint(75, 920)
            ended = (datetime.fromisoformat(started.replace("Z", "+00:00")) + timedelta(seconds=dur)).isoformat().replace("+00:00", "Z")
            is_anon = (si % 4 == 3)
            dev = acc_devices[si % len(acc_devices)]
            viewed_cats = rng.sample([p["category"] for p in CATALOG], k=rng.randint(1, 2))
            if si % 3 == 0:
                viewed_cats = list(dict.fromkeys([*spec["cats"][:1], *viewed_cats]))
            sample_prod = rng.choice(CATALOG)
            cart_events = []
            if si in {0, 2, 5}:
                cart_events.append(
                    {
                        "sku": sample_prod["sku"],
                        "productCategory": sample_prod["category"],
                        "action": "add",
                        "quantity": rng.randint(4, 25),
                        "occurredAt": started,
                    }
                )
                cart_events.append(
                    {
                        "sku": sample_prod["sku"],
                        "productCategory": sample_prod["category"],
                        "action": "abandon" if si in {0, 2} else "checkout",
                        "quantity": rng.randint(4, 25),
                        "occurredAt": ended,
                    }
                )
            sess_rec = {
                "id": f"sess-{session_seq:04d}",
                "sessionId": f"SID-{session_seq:05d}",
                "accountId": None if is_anon else spec["id"],
                "anonymousId": f"anon-{spec['id'][:6]}-{si:02d}" if is_anon else None,
                "deviceId": dev["deviceId"],
                "ipAddress": dev["ipAddress"],
                "pagesViewed": [
                    f"/products/{sample_prod['sku'].lower()}",
                    f"/categories/{viewed_cats[0].lower().replace(' ', '-').replace('&', 'and')}",
                    "/datasheets/thermal-guide",
                ],
                "categoriesViewed": viewed_cats,
                "searches": rng.sample(SEARCH_TERMS, k=rng.randint(1, 2)),
                "cartEvents": cart_events,
                "startedAt": started,
                "endedAt": ended,
                "timeOnSiteSec": dur,
                "erased": False,
                "purposeMeta": {
                    "purpose": "b2b_buying_intent_measurement",
                    "lawfulBasis": "legitimate_interest",
                    "retentionUntil": "2027-06-30",
                    "collectedAt": started,
                },
                "validFrom": _iso_day(days_ago),
                "ingestedAt": started,
                "invalidatedAt": None,
                "provenanceId": f"prov-{spec['id']}-sess-{session_seq}",
            }
            acc_sessions.append(sess_rec)
            sessions_all.append(sess_rec)
            session_seq += 1

        # External signals: >= 25 across accounts (here 30 total: corroborating, single weak, conflicting, >90d stale)
        acc_signals: list[dict[str, Any]] = []
        sig_defs = []
        if idx < 12:
            sig_defs.append(("import_record", f"HSN {cat_items[0]['hsnCode']} Component Imports", f"Port import manifest shows repeat shipments for {spec['name']}.", "dgft_import_manifest", 0.82, rng.randint(5, 40)))
        if idx < 10:
            sig_defs.append(("tender", f"GeM/State Automation Tender ({hub['city']})", f"Active public tender matching {', '.join(spec['cats'][:2])}.", "gem_public_tenders", 0.88, rng.randint(3, 28)))
        if idx < 8:
            sig_defs.append(("hiring", f"Hiring: {spec['cats'][0]} Systems Engineer", f"Company-level career posting (no personal profiles) signals expansion line.", "company_careers_page", 0.62, rng.randint(10, 45) if idx % 2 == 0 else rng.randint(105, 160)))
        for skind, stitle, ssum, slabel, sweight, days_ago in sig_defs:
            obs = _iso_day(days_ago)
            sig_rec = {
                "id": f"extsig-{signal_seq:03d}",
                "signalKind": skind,
                "title": stitle,
                "summary": ssum,
                "hsnCodes": list({p["hsnCode"] for p in cat_items[:2]}),
                "productCategories": list(spec["cats"][:2]),
                "valueInrLakhs": round(rng.uniform(12.0, 85.0), 1) if skind in {"import_record", "tender"} else None,
                "observedAt": obs,
                "lastSeenAt": obs,
                "sourceLabel": slabel,
                "sourceUrl": f"https://public-records.example.invalid/{slabel}/{signal_seq}",
                "sourceWeight": sweight,
                "provenanceId": f"prov-{spec['id']}-ext-{signal_seq}",
                "validFrom": obs,
                "validUntil": None,
                "ingestedAt": _iso_ts(max(0, days_ago - 1), 14, 0),
                "invalidatedAt": None,
            }
            acc_signals.append(sig_rec)
            external_signals_all.append({**sig_rec, "accountId": spec["id"]})
            signal_seq += 1

        # Add 1 deliberately weak single-source blog signal + 1 >90d stale signal on first account for UI demo
        if idx == 0:
            weak_rec = {
                "id": f"extsig-{signal_seq:03d}",
                "signalKind": "registry_filing",
                "title": "Trade directory note: potential Line 4 expansion",
                "summary": "Uncorroborated third-party directory mention; verify with plant contact.",
                "hsnCodes": ["8501"],
                "productCategories": ["Servo Drives"],
                "valueInrLakhs": None,
                "observedAt": _iso_day(112),
                "lastSeenAt": _iso_day(112),
                "sourceLabel": "unknown_trade_blog",
                "sourceUrl": None,
                "sourceWeight": 0.42,
                "provenanceId": f"prov-{spec['id']}-ext-{signal_seq}",
                "validFrom": _iso_day(112),
                "validUntil": None,
                "ingestedAt": _iso_ts(110, 12, 0),
                "invalidatedAt": None,
            }
            acc_signals.append(weak_rec)
            external_signals_all.append({**weak_rec, "accountId": spec["id"]})
            signal_seq += 1

        # Build AccountRecord summary payload
        arr_lakhs = round(sum(o["totalValueInr"] for o in acc_orders) / 100000.0, 2)
        accounts.append(
            {
                "id": spec["id"],
                "name": spec["name"],
                "tradeName": spec["typo"],
                "industry": spec["industry"],
                "region": f"{hub['city']}, {hub['state']} ({hub['territory']})",
                "owner": spec["owner"],
                "arrInrLakhs": arr_lakhs,
                "tenantId": TENANT_ID,
                "territory": hub["territory"],
                "hierarchy": {
                    "commercialGroup": spec["group"],
                    "legalEntity": spec["name"],
                    "pan": spec["pan"],
                    "cin": spec["cin"],
                    "gstin": gstin,
                    "siteName": f"{hub['city']} Primary Plant",
                },
                "activeFire": {
                    "hasFire": bool(spec["fire"]),
                    "ticketId": "ZENDESK-8841" if spec["fire"] else None,
                    "severity": "P1" if spec["fire"] else None,
                    "summary": "P1 Line-Down Escalation: 48V BLDC servo controller thermal fault." if spec["fire"] else None,
                },
                "contestedCluster": {"isContested": False, "resolutionVersion": 2},
                "emailDomains": [spec["domain"]],
                "phones": [spec["phone"]],
                "addresses": [bill_addr, ship_addr],
                "productCategories": list(spec["cats"]),
                "orders": acc_orders,
                "webSessions": acc_sessions,
                "devices": acc_devices,
                "externalSignals": acc_signals,
                "corroborations": {},
                "buyingStage": None,
                "likelyNextNeeds": [],
                "primaryContact": {
                    "id": f"stk-{spec['id'][:6]}-1",
                    "name": cname,
                    "role": crole,
                    "department": "Engineering",
                    "email": cemail,
                    "phone": spec["phone"],
                },
            }
        )

    # 10 never-ordered public-record prospects (order_count = 0 strictly)
    prospects: list[dict[str, Any]] = []
    for pi, pspec in enumerate(PROSPECT_SPECS):
        hub = HUBS[pspec["hub"]]
        gstin = make_gstin(hub["stateCode"], pspec["pan"], "1")
        obs_imp = _iso_day(14 + pi * 5)
        obs_ten = _iso_day(9 + pi * 4)
        p_signals = [
            {
                "id": f"psig-{pi + 1}-imp",
                "signalKind": "import_record",
                "title": f"Import shipments for HSN {', '.join(pspec['hsn'][:2])}",
                "summary": f"Public port import records show commercial demand matching {', '.join(pspec['cats'][:2])}.",
                "hsnCodes": pspec["hsn"],
                "productCategories": pspec["cats"],
                "valueInrLakhs": round(28.0 + pi * 6.5, 1),
                "observedAt": obs_imp,
                "lastSeenAt": obs_imp,
                "sourceLabel": "dgft_import_manifest",
                "sourceUrl": None,
                "sourceWeight": 0.84,
                "provenanceId": f"prov-{pspec['id']}-imp",
                "validFrom": obs_imp,
                "validUntil": None,
                "ingestedAt": _iso_ts(12 + pi * 4, 10, 0),
                "invalidatedAt": None,
            },
            {
                "id": f"psig-{pi + 1}-ten",
                "signalKind": "tender" if pi % 2 == 0 else "hiring",
                "title": (
                    f"Public tender for {pspec['cats'][0]} ({hub['city']})"
                    if pi % 2 == 0
                    else f"Company hiring: {pspec['cats'][0]} Controls Engineer"
                ),
                "summary": "Public company-level signal — zero personal profiles scraped.",
                "hsnCodes": pspec["hsn"][:2],
                "productCategories": pspec["cats"][:2],
                "valueInrLakhs": round(40.0 + pi * 4.0, 1) if pi % 2 == 0 else None,
                "observedAt": obs_ten,
                "lastSeenAt": obs_ten,
                "sourceLabel": "gem_public_tenders" if pi % 2 == 0 else "company_careers_page",
                "sourceUrl": None,
                "sourceWeight": 0.86 if pi % 2 == 0 else 0.68,
                "provenanceId": f"prov-{pspec['id']}-ten",
                "validFrom": obs_ten,
                "validUntil": None,
                "ingestedAt": _iso_ts(8 + pi * 3, 12, 0),
                "invalidatedAt": None,
            },
        ]
        prospects.append(
            {
                "id": pspec["id"],
                "companyName": pspec["name"],
                "legalEntity": pspec["name"],
                "pan": pspec["pan"],
                "gstin": gstin,
                "cin": pspec["cin"],
                "industry": pspec["industry"],
                "address": _make_address(hub, 200 + pi * 7, "registered"),
                "productCategories": pspec["cats"],
                "hsnCodes": pspec["hsn"],
                "orderCount": 0,
                "externalSignals": p_signals,
                "provenance": {
                    s["provenanceId"]: {
                        "id": s["provenanceId"],
                        "epistemic": "OBSERVED_FACT",
                        "connector": s["sourceLabel"],
                        "sourceLabel": s["sourceLabel"],
                        "sha256Prefix": sha8(f"{pspec['id']}:{s['id']}"),
                        "validFrom": s["validFrom"],
                        "validUntil": None,
                        "ingestedAt": s["ingestedAt"],
                        "excerpt": s["summary"],
                        "confidence": s["sourceWeight"],
                    }
                    for s in p_signals
                },
                "lastSeenAt": obs_ten,
                "tenantId": TENANT_ID,
                "territory": hub["territory"],
            }
        )

    entity_types = [
        {
            "typeKey": "iso_certification",
            "displayName": "ISO / Aerospace Certification",
            "description": "Extensible quality and safety certification linked to an account.",
            "fieldsSchema": {
                "standard": "string",
                "certificateNo": "string",
                "expiresOn": "date",
                "active": "boolean",
            },
            "classification": "business",
            "createdAt": "2026-12-29T00:00:00Z",
        }
    ]
    custom_entities = [
        {
            "entityId": "cert-bajaj-iso9001",
            "typeKey": "iso_certification",
            "accountId": "bajaj-precision-robotics",
            "label": "ISO 9001:2015 Quality Management",
            "attributes": {
                "standard": "ISO 9001:2015",
                "certificateNo": "IN-QMS-2025-4410",
                "expiresOn": "2028-03-31",
                "active": True,
            },
            "provenanceId": "prov-bpr-2",
            "validFrom": "2025-04-01",
            "ingestedAt": "2026-12-26T09:00:00Z",
        },
        {
            "entityId": "cert-sahyadri-as9100d",
            "typeKey": "iso_certification",
            "accountId": "sahyadri-defence-controls",
            "label": "AS9100D Aerospace Quality System",
            "attributes": {
                "standard": "AS9100D",
                "certificateNo": "IN-AERO-2025-9920",
                "expiresOn": "2028-06-30",
                "active": True,
            },
            "provenanceId": "prov-sahyadri-as9100d",
            "validFrom": "2025-07-01",
            "ingestedAt": "2026-12-26T09:00:00Z",
        },
    ]

    bundle = {
        "schemaVersion": "ckg.synthetic.v1",
        "generatedAt": REFERENCE_NOW.isoformat().replace("+00:00", "Z"),
        "seed": 20261229,
        "publicOnlyFlag": "prospects_have_order_count_0",
        "stats": {
            "accounts": len(accounts),
            "prospects": len(prospects),
            "orders": len(orders_all),
            "webSessions": len(sessions_all),
            "devices": len(devices_all),
            "externalSignals": len(external_signals_all),
            "entityTypes": len(entity_types),
            "customEntities": len(custom_entities),
        },
        "products": CATALOG,
        "accounts": accounts,
        "prospects": prospects,
        "entityTypes": entity_types,
        "customEntities": custom_entities,
    }

    # Labeled ER Gold Eval Pairs (addresses, PINs, shared NAT IPs, typos, role emails)
    er_gold = {
        "version": "1.0.0",
        "description": "Labeled ER evaluation pairs for addresses, Indian PIN codes, shared NAT IPs, typos, and personal/role emails.",
        "sharedNatIps": [SHARED_NAT_IP],
        "pairs": [
            {
                "id": "er-true-typo-gstin",
                "category": "true_merge_typo_gstin",
                "expectedDecision": "AUTO_MERGE",
                "left": {
                    "xref_id": "g1-l", "tenant_id": TENANT_ID, "source_system": "erp", "source_record_id": "erp-1", "episode_id": "ep-1",
                    "name": "Apex Robotics & Drives Pvt. Ltd.", "pan": "AAECA1024B", "gstin": make_gstin("29", "AAECA1024B"),
                    "city": "Bengaluru", "pin_codes": ["560058"], "shipping_addresses": ["Plot 16, Peenya Industrial Area Phase 3, Bengaluru 560058"],
                },
                "right": {
                    "xref_id": "g1-r", "tenant_id": TENANT_ID, "source_system": "web", "source_record_id": "web-1", "episode_id": "ep-2",
                    "name": "Apex Robotix Pvt", "gstin": make_gstin("29", "AAECA1024B"),
                    "city": "Bengaluru", "pin_codes": ["560058"], "shipping_addresses": ["Plot 16, Peenya Ind Area Ph 3, Bengaluru 560058"],
                },
            },
            {
                "id": "er-true-multisite-pan-domain",
                "category": "true_merge_multisite_pan",
                "expectedDecision": "AUTO_MERGE",
                "left": {
                    "xref_id": "g2-l", "tenant_id": TENANT_ID, "source_system": "erp", "source_record_id": "erp-2", "episode_id": "ep-3",
                    "name": "Bajaj Precision Robotics Pvt. Ltd.", "pan": "AABCB4821K", "gstin": make_gstin("27", "AABCB4821K"),
                    "domain": "bajajrobotics.in", "city": "Pune", "pin_codes": ["411026"], "shipping_addresses": ["Plot 10, Bhosari MIDC Sector 7, Pune 411026"],
                },
                "right": {
                    "xref_id": "g2-r", "tenant_id": TENANT_ID, "source_system": "erp", "source_record_id": "erp-3", "episode_id": "ep-4",
                    "name": "Bajaj Precision Robotics - Bengaluru Plant", "gstin": make_gstin("29", "AABCB4821K"),
                    "domain": "bajajrobotics.in", "city": "Bengaluru", "pin_codes": ["560058"], "shipping_addresses": ["Plot 40, Peenya Industrial Area Phase 3, Bengaluru 560058"],
                },
            },
            {
                "id": "er-neg-gmail",
                "category": "negative_personal_email",
                "expectedDecisionNot": "AUTO_MERGE",
                "left": {
                    "xref_id": "g3-l", "tenant_id": TENANT_ID, "source_system": "web", "source_record_id": "web-3", "episode_id": "ep-5",
                    "name": "Alpha Motors India", "email": "buyer.india@gmail.com", "city": "Pune", "pin_codes": ["411026"],
                },
                "right": {
                    "xref_id": "g3-r", "tenant_id": TENANT_ID, "source_system": "web", "source_record_id": "web-4", "episode_id": "ep-6",
                    "name": "Zenith Controls Pune", "email": "buyer.india@gmail.com", "city": "Pune", "pin_codes": ["411026"],
                },
            },
            {
                "id": "er-neg-role-email",
                "category": "negative_role_email",
                "expectedDecisionNot": "AUTO_MERGE",
                "left": {
                    "xref_id": "g4-l", "tenant_id": TENANT_ID, "source_system": "web", "source_record_id": "web-5", "episode_id": "ep-7",
                    "name": "Kaveri Components", "email": "purchase@element14.com", "city": "Chennai",
                },
                "right": {
                    "xref_id": "g4-r", "tenant_id": TENANT_ID, "source_system": "web", "source_record_id": "web-6", "episode_id": "ep-8",
                    "name": "Malabar Hydraulics", "email": "purchase@element14.com", "city": "Chennai",
                },
            },
            {
                "id": "er-neg-shared-nat-ip-and-pin",
                "category": "negative_shared_nat_ip_industrial_pin",
                "expectedDecisionNot": "AUTO_MERGE",
                "expectSharedIpBlocked": True,
                "left": {
                    "xref_id": "g5-l", "tenant_id": TENANT_ID, "source_system": "web", "source_record_id": "web-7", "episode_id": "ep-9",
                    "name": "Apex Robotics & Drives Pvt. Ltd.", "ip_addresses": [SHARED_NAT_IP], "pin_codes": [SHARED_ESTATE_PIN], "city": "Bengaluru",
                },
                "right": {
                    "xref_id": "g5-r", "tenant_id": TENANT_ID, "source_system": "web", "source_record_id": "web-8", "episode_id": "ep-10",
                    "name": "Peenya CNC Spindles LLP", "ip_addresses": [SHARED_NAT_IP], "pin_codes": [SHARED_ESTATE_PIN], "city": "Bengaluru",
                },
            },
            {
                "id": "er-neg-shared-nat-ip-third-company",
                "category": "negative_shared_nat_ip_industrial_pin",
                "expectedDecisionNot": "AUTO_MERGE",
                "expectSharedIpBlocked": True,
                "left": {
                    "xref_id": "g6-l", "tenant_id": TENANT_ID, "source_system": "web", "source_record_id": "web-9", "episode_id": "ep-11",
                    "name": "Peenya CNC Spindles LLP", "ip_addresses": [SHARED_NAT_IP], "pin_codes": [SHARED_ESTATE_PIN], "city": "Bengaluru",
                },
                "right": {
                    "xref_id": "g6-r", "tenant_id": TENANT_ID, "source_system": "web", "source_record_id": "web-10", "episode_id": "ep-12",
                    "name": "Kaveri Solar Inverters Pvt. Ltd.", "ip_addresses": [SHARED_NAT_IP], "pin_codes": [SHARED_ESTATE_PIN], "city": "Bengaluru",
                },
            },
            {
                "id": "er-borderline-phone-fuzzy-no-gstin",
                "category": "borderline_possible_match",
                "expectedDecision": "POSSIBLE_MATCH",
                "left": {
                    "xref_id": "g7-l", "tenant_id": TENANT_ID, "source_system": "crm", "source_record_id": "crm-7", "episode_id": "ep-13",
                    "name": "Deccan Motion Systems", "phone": "+919822544556", "city": "Pune",
                },
                "right": {
                    "xref_id": "g7-r", "tenant_id": TENANT_ID, "source_system": "web", "source_record_id": "web-14", "episode_id": "ep-14",
                    "name": "Deccan Motion Sys", "phone": "9822544556", "city": "Nagpur",
                },
            },
        ],
    }

    return bundle, er_gold


def main() -> None:
    bundle, er_gold = build_bundle()
    payload = json.dumps(bundle, indent=2, ensure_ascii=False)
    SCRIPTS_OUT.write_text(payload, encoding="utf-8")
    API_SAMPLE_OUT.parent.mkdir(parents=True, exist_ok=True)
    API_SAMPLE_OUT.write_text(payload, encoding="utf-8")
    ER_GOLD_OUT.parent.mkdir(parents=True, exist_ok=True)
    ER_GOLD_OUT.write_text(json.dumps(er_gold, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Generated {SCRIPTS_OUT} ({bundle['stats']})")
    print(f"Copied {API_SAMPLE_OUT}")
    print(f"Generated {ER_GOLD_OUT} ({len(er_gold['pairs'])} labeled pairs)")


if __name__ == "__main__":
    main()
