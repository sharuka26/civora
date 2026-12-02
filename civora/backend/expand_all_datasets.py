import os
import sys

backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

import tn_dataset_full
from generate_extra_schemes import NEW_SCHEMES
from generate_extra_exams_jobs import NEW_EXAMS, NEW_JOBS

total_schemes = tn_dataset_full.FULL_SCHEMES + NEW_SCHEMES
total_exams = tn_dataset_full.FULL_EXAMS + NEW_EXAMS
total_jobs = tn_dataset_full.FULL_JOBS + NEW_JOBS

print(f"Total Combined Schemes: {len(total_schemes)}")
print(f"Total Combined Exams: {len(total_exams)}")
print(f"Total Combined Jobs: {len(total_jobs)}")
print(f"Grand Total Opportunities: {len(total_schemes) + len(total_exams) + len(total_jobs)}")

# Re-write tn_dataset_full.py with all combined records
output_file = os.path.join(backend_dir, "tn_dataset_full.py")
with open(output_file, "w", encoding="utf-8") as f:
    f.write('"""\nCIVORA - 100% Tamil Nadu Government Comprehensive Dataset (100+ Schemes, 100+ Exams, 100+ Jobs)\n"""\n\n')
    f.write(f"FULL_SCHEMES = {repr(total_schemes)}\n\n")
    f.write(f"FULL_EXAMS = {repr(total_exams)}\n\n")
    f.write(f"FULL_JOBS = {repr(total_jobs)}\n\n")

print(f"Updated {output_file} successfully.")
