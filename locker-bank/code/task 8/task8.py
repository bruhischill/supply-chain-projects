# task8.py - team machas
# creates redesigned modular tower definitions
# defines exact locker mixes for 6 redesigned modular tower types
# saves definitions as JSON and CSV for use in Task 9 & 10

import json
import os
import pandas as pd

def create_redesigned_modular_tower_definitions():
    print("--- Running Task 8: REDESIGN Modular Tower Modules ---")
    tower_definitions = [
        {
            "TowerID": "T1_Mod_Balanced",
            "Has_Module": True, # 6 units
            "Small_Count": 4, "Small_Size_ft3": 2,   # 4 * 1 = 4 units
            "Medium_Count": 10, "Medium_Size_ft3": 6, # 10 * 2 = 20 units
            "Large_Count": 0, "Large_Size_ft3": 12,  # 0 * 3 = 0 units
            "XLarge_Count": 0, "XLarge_Size_ft3": 18, # 0 * 4 = 0 units
            "Notes": "Primary tower with screen. Mix is aligned with average demand."
        },
        {
            "TowerID": "T2_Mod_HighTraffic",
            "Has_Module": True, # 6 units
            "Small_Count": 0, "Small_Size_ft3": 2,  # 0 * 1 = 0 units
            "Medium_Count": 3, "Medium_Size_ft3": 6, # 3 * 2 = 6 units
            "Large_Count": 6, "Large_Size_ft3": 12,  # 6 * 3 = 18 units
            "XLarge_Count": 0, "XLarge_Size_ft3": 18, # 0 * 4 = 0 units
            "Notes": "Screen tower for high-turnover areas, focusing on S/M parcels."
        },
        {
            "TowerID": "T3_Storage_SmallDense",
            "Has_Module": False, # 0 units
            "Small_Count": 8, "Small_Size_ft3": 2,  # 8 * 1 = 8 units
            "Medium_Count": 3, "Medium_Size_ft3": 6, # 3 * 2 = 6 units
            "Large_Count": 4, "Large_Size_ft3": 12,  # 4 * 3 = 12 units
            "XLarge_Count": 1, "XLarge_Size_ft3": 18, # 1 * 4 = 4 units
            "Notes": "Hyper-specialized for high-volume, small-parcel demand."
        },
        {
            "TowerID": "T4_Storage_MediumDense",
            "Has_Module": False, # 0 units
            "Small_Count": 0, "Small_Size_ft3": 2,   # 0 * 1 = 0 units
            "Medium_Count": 15, "Medium_Size_ft3": 6, # 15 * 2 = 30 units
            "Large_Count": 0, "Large_Size_ft3": 12,  # 0 * 3 = 0 units
            "XLarge_Count": 0, "XLarge_Size_ft3": 18, # 0 * 4 = 0 units
            "Notes": "Hyper-specialized for the most common parcel size (Medium)."
        },
        {
            "TowerID": "T5_Storage_LargeHeavy",
            "Has_Module": False, # 0 units
            "Small_Count": 0, "Small_Size_ft3": 2,   # 0 * 1 = 0 units
            "Medium_Count": 3, "Medium_Size_ft3": 6, # 3 * 2 = 6 units
            "Large_Count": 8, "Large_Size_ft3": 12,  # 8 * 3 = 24 units
            "XLarge_Count": 0, "XLarge_Size_ft3": 18, # 0 * 4 = 0 units
            "Notes": "A true 'heavy' tower to solve Large locker deficits during peak season."
        },
        {
            "TowerID": "T6_Storage_XLargeDepot",
            "Has_Module": False, # 0 units
            "Small_Count": 0, "Small_Size_ft3": 2,   # 0 * 1 = 0 units
            "Medium_Count": 1, "Medium_Size_ft3": 6, # 1 * 2 = 2 units
            "Large_Count": 0, "Large_Size_ft3": 12,  # 0 * 3 = 0 units
            "XLarge_Count": 7, "XLarge_Size_ft3": 18, # 7 * 4 = 28 units
            "Notes": "A specialized depot for X-Large parcels, the worst-performing category."
        }
    ]

    # verification of grid unit counts
    print("\nVerifying grid unit counts for each redesigned tower...")
    for tower in tower_definitions:
        grid_map = {'Small': 1, 'Medium': 2, 'Large': 3, 'XLarge': 4}
        module_units = 6 if tower["Has_Module"] else 0
        locker_units = (
            tower.get("Small_Count", 0) * grid_map['Small'] +
            tower.get("Medium_Count", 0) * grid_map['Medium'] +
            tower.get("Large_Count", 0) * grid_map['Large'] +
            tower.get("XLarge_Count", 0) * grid_map['XLarge']
        )
        total_units = module_units + locker_units
        
        expected_units = 30
        if total_units != expected_units:
            print(f"  [WARNING] {tower['TowerID']:<25} uses {total_units} units, but expected {expected_units}.")
        else:
            print(f"  [OK]      {tower['TowerID']:<25} correctly uses {total_units} grid units.")

    try:
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    except NameError:
        BASE_DIR = os.getcwd() 
        
    OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs', 'task8')
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    json_path = os.path.join(OUTPUT_DIR, 'task8_modular_tower_definitions.json')
    csv_path = os.path.join(OUTPUT_DIR, 'task8_modular_tower_definitions.csv')

    # save json 
    with open(json_path, 'w') as f:
        json.dump(tower_definitions, f, indent=4)
    print(f"\nSuccessfully saved REDESIGNED JSON definitions to:\n{json_path}")

    # save csv
    df = pd.DataFrame(tower_definitions)
    df.to_csv(csv_path, index=False)
    print(f"\nSuccessfully saved REDESIGNED human-readable CSV definitions to:\n{csv_path}")

if __name__ == "__main__":
    create_redesigned_modular_tower_definitions()

