-- CIVORA - Tamil Nadu Government Enriched Dataset for civora_db (MySQL)
-- Strictly Verified Official Tamil Nadu State Government Sources
-- Safe idempotent execution: No duplicates, preserves existing data.
USE civora_db;


INSERT INTO government_schemes
    (scheme_name, description, department, government_level, state, category, benefits, application_deadline, required_documents, official_application_url, official_source_url, status)
SELECT 'E.V.R. Maniammaiyar Ninaivu Marriage Assistance Scheme for Daughters of Poor Widows', 'Financial assistance and sovereign gold coin for marriage of daughters of poor widow mothers in Tamil Nadu.', 'Department of Social Welfare & Women Empowerment, Government of Tamil Nadu', 'State', 'Tamil Nadu', 'Social Welfare & Women Empowerment', 'Scheme I (Non-graduate): Rs.25,000 via ECS + 8 grams (1 sovereign) 22K gold coin for Thirumangalyam. Scheme II (Degree/Diploma): Rs.50,000 + 8 grams gold coin.', '2026-12-31', 'Widow Certificate, Bride Death/Study Certificate, 10th/12th or Degree Certificate, Community Certificate, Income Certificate, Smart Ration Card, Aadhaar Card, Marriage Invitation', 'https://tnsocialwelfare.tn.gov.in', 'Department of Social Welfare and Women Empowerment, Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_schemes WHERE scheme_name = 'E.V.R. Maniammaiyar Ninaivu Marriage Assistance Scheme for Daughters of Poor Widows');

SET @s_id = (SELECT scheme_id FROM government_schemes WHERE scheme_name = 'E.V.R. Maniammaiyar Ninaivu Marriage Assistance Scheme for Daughters of Poor Widows');
INSERT INTO scheme_eligibility_rules
    (scheme_id, minimum_age, maximum_age, required_qualification, income_limit, state_requirement, category_requirement, additional_requirements)
SELECT @s_id, 18, 40, 'SSLC (10th Pass)', 72000, 'Tamil Nadu', NULL, 'Daughter of a poor widow residing in Tamil Nadu; income limit Rs.72,000 p.a.'
WHERE @s_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM scheme_eligibility_rules WHERE scheme_id = @s_id);


INSERT INTO government_schemes
    (scheme_name, description, department, government_level, state, category, benefits, application_deadline, required_documents, official_application_url, official_source_url, status)
SELECT 'Annai Teresa Ninaivu Marriage Assistance Scheme for Orphan Girls', 'Financial assistance and gold coin for the marriage of destitute orphan girls in Tamil Nadu to assist in establishing a family life.', 'Department of Social Welfare & Women Empowerment, Government of Tamil Nadu', 'State', 'Tamil Nadu', 'Social Welfare & Women Empowerment', 'Scheme I: Rs.25,000 cash grant + 8g 22K gold coin. Scheme II (Graduates/Diploma): Rs.50,000 cash grant + 8g 22K gold coin.', '2026-12-31', 'Orphan Certificate (from MP/MLA/Tahsildar), Parents Death Certificates, Educational Marksheet/Degree, Aadhaar Card, Community Certificate, Marriage Invitation', 'https://tnsocialwelfare.tn.gov.in', 'Department of Social Welfare and Women Empowerment, Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_schemes WHERE scheme_name = 'Annai Teresa Ninaivu Marriage Assistance Scheme for Orphan Girls');

SET @s_id = (SELECT scheme_id FROM government_schemes WHERE scheme_name = 'Annai Teresa Ninaivu Marriage Assistance Scheme for Orphan Girls');
INSERT INTO scheme_eligibility_rules
    (scheme_id, minimum_age, maximum_age, required_qualification, income_limit, state_requirement, category_requirement, additional_requirements)
SELECT @s_id, 18, 40, 'SSLC (10th Pass)', NULL, 'Tamil Nadu', NULL, 'Orphan girl with no parents; no income limit applies.'
WHERE @s_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM scheme_eligibility_rules WHERE scheme_id = @s_id);


INSERT INTO government_schemes
    (scheme_name, description, department, government_level, state, category, benefits, application_deadline, required_documents, official_application_url, official_source_url, status)
SELECT 'Chief Minister''s Girl Child Protection Scheme', 'Financial protection and education incentive deposits for families with only one or two girl children and no male issue.', 'Department of Social Welfare & Women Empowerment, Government of Tamil Nadu', 'State', 'Tamil Nadu', 'Children & Family Welfare', 'Scheme I (One girl child): Rs.50,000 fixed deposit. Scheme II (Two girl children): Rs.25,000 fixed deposit each, maturing at age 18, plus annual educational grant of Rs.1,800 from Class 6 onwards.', '2026-12-31', 'Birth Certificate of Girl Child, Sterilization Certificate of parent, Income Certificate, Community Certificate, Smart Ration Card, Aadhaar Card', 'https://tnsocialwelfare.tn.gov.in', 'Department of Social Welfare and Women Empowerment, Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_schemes WHERE scheme_name = 'Chief Minister''s Girl Child Protection Scheme');

SET @s_id = (SELECT scheme_id FROM government_schemes WHERE scheme_name = 'Chief Minister''s Girl Child Protection Scheme');
INSERT INTO scheme_eligibility_rules
    (scheme_id, minimum_age, maximum_age, required_qualification, income_limit, state_requirement, category_requirement, additional_requirements)
SELECT @s_id, 0, 18, NULL, 72000, 'Tamil Nadu', NULL, 'Families with only 1 or 2 girl children and no male child; parent underwent sterilization.'
WHERE @s_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM scheme_eligibility_rules WHERE scheme_id = @s_id);


INSERT INTO government_schemes
    (scheme_name, description, department, government_level, state, category, benefits, application_deadline, required_documents, official_application_url, official_source_url, status)
SELECT 'Sathiyavani Muthu Ammaiyar Ninaivu Free Sewing Machine Scheme', 'Supply of motorized sewing machines free of cost to widows, deserted wives, destitute women and physically challenged women.', 'Department of Social Welfare & Women Empowerment, Government of Tamil Nadu', 'State', 'Tamil Nadu', 'Women & Livelihood', 'Free motorized sewing machine with accessories and warranty to enable self-employment.', '2026-11-30', 'Tailoring Course Completion Certificate, Income Certificate, Destitute/Widow/Disability Certificate, Aadhaar Card, Community Certificate, Ration Card', 'https://tnsocialwelfare.tn.gov.in', 'Department of Social Welfare and Women Empowerment, Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_schemes WHERE scheme_name = 'Sathiyavani Muthu Ammaiyar Ninaivu Free Sewing Machine Scheme');

SET @s_id = (SELECT scheme_id FROM government_schemes WHERE scheme_name = 'Sathiyavani Muthu Ammaiyar Ninaivu Free Sewing Machine Scheme');
INSERT INTO scheme_eligibility_rules
    (scheme_id, minimum_age, maximum_age, required_qualification, income_limit, state_requirement, category_requirement, additional_requirements)
SELECT @s_id, 20, 45, 'SSLC (10th Pass)', 72000, 'Tamil Nadu', NULL, 'Widows, deserted wives, or physically challenged women with tailoring training certification.'
WHERE @s_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM scheme_eligibility_rules WHERE scheme_id = @s_id);


INSERT INTO government_schemes
    (scheme_name, description, department, government_level, state, category, benefits, application_deadline, required_documents, official_application_url, official_source_url, status)
SELECT 'TAHDCO Entrepreneurship Support Scheme (CM-ARISE)', 'Subsidized business loans and capital subsidy for Scheduled Caste and Scheduled Tribe entrepreneurs to launch or expand MSME enterprises.', 'Tamil Nadu Adi Dravidar Housing and Development Corporation (TAHDCO)', 'State', 'Tamil Nadu', 'Business & Entrepreneurship', 'Capital subsidy of 35% of the project cost up to Rs.3,50,000 + 6% interest subsidy on bank term loans.', '2026-10-31', 'Community Certificate (SC/ST), Family Income Certificate (below Rs.3 Lakhs), Project Proposal & Quotations, Aadhaar Card, Smart Ration Card, Bank Account Details', 'https://tahdco.tn.gov.in', 'TAHDCO, Government of Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_schemes WHERE scheme_name = 'TAHDCO Entrepreneurship Support Scheme (CM-ARISE)');

SET @s_id = (SELECT scheme_id FROM government_schemes WHERE scheme_name = 'TAHDCO Entrepreneurship Support Scheme (CM-ARISE)');
INSERT INTO scheme_eligibility_rules
    (scheme_id, minimum_age, maximum_age, required_qualification, income_limit, state_requirement, category_requirement, additional_requirements)
SELECT @s_id, 18, 55, 'SSLC (10th Pass)', 300000, 'Tamil Nadu', 'SC', 'Belonging to SC/ST community residing in Tamil Nadu; project proposal approved by bank.'
WHERE @s_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM scheme_eligibility_rules WHERE scheme_id = @s_id);


INSERT INTO government_schemes
    (scheme_name, description, department, government_level, state, category, benefits, application_deadline, required_documents, official_application_url, official_source_url, status)
SELECT 'TAHDCO Fast Track Power Supply Scheme for SC/ST Farmers', 'Subsidy assistance for agricultural electricity connection charges payable to TANGEDCO/TNPDCL for SC/ST farmers.', 'Tamil Nadu Adi Dravidar Housing and Development Corporation (TAHDCO)', 'State', 'Tamil Nadu', 'Agriculture & Rural Development', '90% government subsidy on TANGEDCO power supply infrastructure charges; beneficiary pays only 10%.', '2026-11-15', 'Patta, Chitta, Adangal, Well/Borewell Certificate, Community Certificate (SC/ST), Income Certificate, Aadhaar Card', 'https://tahdco.tn.gov.in', 'TAHDCO, Government of Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_schemes WHERE scheme_name = 'TAHDCO Fast Track Power Supply Scheme for SC/ST Farmers');

SET @s_id = (SELECT scheme_id FROM government_schemes WHERE scheme_name = 'TAHDCO Fast Track Power Supply Scheme for SC/ST Farmers');
INSERT INTO scheme_eligibility_rules
    (scheme_id, minimum_age, maximum_age, required_qualification, income_limit, state_requirement, category_requirement, additional_requirements)
SELECT @s_id, 18, 65, NULL, 300000, 'Tamil Nadu', 'SC', 'SC/ST farmer owning agricultural land with borewell/open well in Tamil Nadu.'
WHERE @s_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM scheme_eligibility_rules WHERE scheme_id = @s_id);


INSERT INTO government_schemes
    (scheme_name, description, department, government_level, state, category, benefits, application_deadline, required_documents, official_application_url, official_source_url, status)
SELECT 'TAHDCO Financial Assistance for Higher Studies Abroad', 'Scholarship and tuition assistance for SC and ST meritorious students pursuing postgraduate/doctoral studies in top global universities.', 'Tamil Nadu Adi Dravidar Housing and Development Corporation (TAHDCO)', 'State', 'Tamil Nadu', 'Higher Education & Scholarships', 'Financial assistance up to Rs.36,00,000 for the full degree program or total tuition fee reimbursement.', '2026-10-31', 'Foreign University Unconditional Offer Letter, Visa copy, Passport copy, Degree Certificates, Community Certificate (SC/ST), Income Certificate, Bank Details', 'https://tahdco.tn.gov.in', 'TAHDCO, Government of Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_schemes WHERE scheme_name = 'TAHDCO Financial Assistance for Higher Studies Abroad');

SET @s_id = (SELECT scheme_id FROM government_schemes WHERE scheme_name = 'TAHDCO Financial Assistance for Higher Studies Abroad');
INSERT INTO scheme_eligibility_rules
    (scheme_id, minimum_age, maximum_age, required_qualification, income_limit, state_requirement, category_requirement, additional_requirements)
SELECT @s_id, 20, 35, 'Undergraduate (UG / Bachelor Degree)', 800000, 'Tamil Nadu', 'SC', 'SC/ST candidates with admission in top QS/Times ranking world universities.'
WHERE @s_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM scheme_eligibility_rules WHERE scheme_id = @s_id);


INSERT INTO government_schemes
    (scheme_name, description, department, government_level, state, category, benefits, application_deadline, required_documents, official_application_url, official_source_url, status)
SELECT 'Naan Mudhalvan All India Civil Services Free Coaching & Monthly Incentive Scheme', 'Monthly stipend and residential coaching support for Tamil Nadu youth preparing for UPSC / TNPSC Civil Services Preliminary Examinations.', 'Tamil Nadu Skill Development Corporation (TNSDC) & Anna Administrative Staff College', 'State', 'Tamil Nadu', 'Competitive Exam Coaching', 'Rs.7,500 monthly stipend for 10 months to 1,000 selected aspirants, plus Rs.25,000 one-time incentive on clearing the Preliminary examination.', '2026-09-30', 'Degree Certificate / Provisional, Screening Test Hall Ticket, Aadhaar Card, Bank Passbook, Community Certificate', 'https://www.naanmudhalvan.tn.gov.in', 'Tamil Nadu Skill Development Corporation', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_schemes WHERE scheme_name = 'Naan Mudhalvan All India Civil Services Free Coaching & Monthly Incentive Scheme');

SET @s_id = (SELECT scheme_id FROM government_schemes WHERE scheme_name = 'Naan Mudhalvan All India Civil Services Free Coaching & Monthly Incentive Scheme');
INSERT INTO scheme_eligibility_rules
    (scheme_id, minimum_age, maximum_age, required_qualification, income_limit, state_requirement, category_requirement, additional_requirements)
SELECT @s_id, 21, 32, 'Undergraduate (UG / Bachelor Degree)', NULL, 'Tamil Nadu', NULL, 'Graduate residing in Tamil Nadu; cleared the state screening test for Civil Services coaching.'
WHERE @s_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM scheme_eligibility_rules WHERE scheme_id = @s_id);


INSERT INTO government_schemes
    (scheme_name, description, department, government_level, state, category, benefits, application_deadline, required_documents, official_application_url, official_source_url, status)
SELECT 'Thozhi Working Women Hostels Scheme', 'Safe, affordable, and modern working women accommodation across all major industrial and metropolitan hubs in Tamil Nadu.', 'Tamil Nadu Working Women Hostels Corporation Limited (TNWWHCL)', 'State', 'Tamil Nadu', 'Women & Housing', 'Subsidized stay (monthly rent Rs.2,500 - Rs.4,000), Wi-Fi, biometric security, hygienic cafeteria, and power backup.', '2026-12-31', 'Employment Offer Letter / Work ID, Aadhaar Card, Address Proof, Emergency Contact Details', 'https://thozhi.tn.gov.in', 'Tamil Nadu Working Women Hostels Corporation Limited', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_schemes WHERE scheme_name = 'Thozhi Working Women Hostels Scheme');

SET @s_id = (SELECT scheme_id FROM government_schemes WHERE scheme_name = 'Thozhi Working Women Hostels Scheme');
INSERT INTO scheme_eligibility_rules
    (scheme_id, minimum_age, maximum_age, required_qualification, income_limit, state_requirement, category_requirement, additional_requirements)
SELECT @s_id, 18, 60, NULL, NULL, 'Tamil Nadu', NULL, 'Working women or women pursuing professional higher education in Tamil Nadu.'
WHERE @s_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM scheme_eligibility_rules WHERE scheme_id = @s_id);


INSERT INTO government_exams
    (exam_name, conducting_organization, description, government_level, state, qualification_required, application_deadline, exam_date, notification_url, application_url, official_source_url, status)
SELECT 'TNUSRB Grade II Police Constables, Jail Warders & Firemen Common Recruitment Exam 2026', 'Tamil Nadu Uniformed Services Recruitment Board (TNUSRB)', 'Direct recruitment for Grade II Police Constables (Armed Reserve and Tamil Nadu Special Police), Jail Warders, and Firemen posts.', 'State', 'Tamil Nadu', 'SSLC (10th Pass)', '2026-10-15', '2026-11-29', 'https://www.tnusrb.tn.gov.in', 'https://www.tnusrb.tn.gov.in', 'Tamil Nadu Uniformed Services Recruitment Board', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_exams WHERE exam_name = 'TNUSRB Grade II Police Constables, Jail Warders & Firemen Common Recruitment Exam 2026');

SET @e_id = (SELECT exam_id FROM government_exams WHERE exam_name = 'TNUSRB Grade II Police Constables, Jail Warders & Firemen Common Recruitment Exam 2026');
INSERT INTO exam_eligibility_rules
    (exam_id, minimum_age, maximum_age, required_qualification, state_requirement, category_requirement, additional_requirements)
SELECT @e_id, 18, 26, 'SSLC (10th Pass)', 'Tamil Nadu', NULL, '10th standard pass with Tamil as a subject; Physical Measurement & Endurance tests mandatory. Upper age relaxed to 28 for BC/MBC, 31 for SC/ST.'
WHERE @e_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM exam_eligibility_rules WHERE exam_id = @e_id);


INSERT INTO government_exams
    (exam_name, conducting_organization, description, government_level, state, qualification_required, application_deadline, exam_date, notification_url, application_url, official_source_url, status)
SELECT 'TN TRB Secondary Grade Teachers (SGT) Recruitment Examination 2026', 'Teachers Recruitment Board, Tamil Nadu (TRB)', 'Recruitment examination for Secondary Grade Teachers in Tamil Nadu Elementary Education and School Education Departments.', 'State', 'Tamil Nadu', 'Diploma in Elementary Education (D.El.Ed) + TNTET Paper I Pass', '2026-10-05', '2026-11-15', 'https://trb.tn.gov.in', 'https://trb.tn.gov.in', 'Teachers Recruitment Board Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_exams WHERE exam_name = 'TN TRB Secondary Grade Teachers (SGT) Recruitment Examination 2026');

SET @e_id = (SELECT exam_id FROM government_exams WHERE exam_name = 'TN TRB Secondary Grade Teachers (SGT) Recruitment Examination 2026');
INSERT INTO exam_eligibility_rules
    (exam_id, minimum_age, maximum_age, required_qualification, state_requirement, category_requirement, additional_requirements)
SELECT @e_id, 18, 53, 'Diploma / Certification', 'Tamil Nadu', NULL, 'D.El.Ed / D.T.Ed and qualified in Tamil Nadu Teacher Eligibility Test (TNTET) Paper I.'
WHERE @e_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM exam_eligibility_rules WHERE exam_id = @e_id);


INSERT INTO government_exams
    (exam_name, conducting_organization, description, government_level, state, qualification_required, application_deadline, exam_date, notification_url, application_url, official_source_url, status)
SELECT 'TN TRB Assistant Professor in Government Arts and Science Colleges 2026', 'Teachers Recruitment Board, Tamil Nadu (TRB)', 'Direct recruitment examination for Assistant Professors across Government Arts, Science and Education Colleges in Tamil Nadu.', 'State', 'Tamil Nadu', 'Master Degree (55%) + NET / SLET / SET / Ph.D.', '2026-10-25', '2026-12-12', 'https://trb.tn.gov.in', 'https://trb.tn.gov.in', 'Teachers Recruitment Board Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_exams WHERE exam_name = 'TN TRB Assistant Professor in Government Arts and Science Colleges 2026');

SET @e_id = (SELECT exam_id FROM government_exams WHERE exam_name = 'TN TRB Assistant Professor in Government Arts and Science Colleges 2026');
INSERT INTO exam_eligibility_rules
    (exam_id, minimum_age, maximum_age, required_qualification, state_requirement, category_requirement, additional_requirements)
SELECT @e_id, 22, 57, 'Postgraduate (PG / Master Degree)', 'Tamil Nadu', NULL, 'Post Graduate with 55% marks and UGC-NET / CSIR-NET / TN SLET / Ph.D.'
WHERE @e_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM exam_eligibility_rules WHERE exam_id = @e_id);


INSERT INTO government_exams
    (exam_name, conducting_organization, description, government_level, state, qualification_required, application_deadline, exam_date, notification_url, application_url, official_source_url, status)
SELECT 'TNTET - Tamil Nadu Teacher Eligibility Test (Paper I & Paper II) 2026', 'Teachers Recruitment Board, Tamil Nadu (TRB)', 'State-level eligibility test mandatory for appointment as Primary (Classes 1-5) and Upper Primary (Classes 6-8) teachers in Tamil Nadu.', 'State', 'Tamil Nadu', 'D.El.Ed (Paper I) / B.Ed with relevant degree (Paper II)', '2026-10-20', '2026-11-22', 'https://trb.tn.gov.in', 'https://trb.tn.gov.in', 'Teachers Recruitment Board Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_exams WHERE exam_name = 'TNTET - Tamil Nadu Teacher Eligibility Test (Paper I & Paper II) 2026');

SET @e_id = (SELECT exam_id FROM government_exams WHERE exam_name = 'TNTET - Tamil Nadu Teacher Eligibility Test (Paper I & Paper II) 2026');
INSERT INTO exam_eligibility_rules
    (exam_id, minimum_age, maximum_age, required_qualification, state_requirement, category_requirement, additional_requirements)
SELECT @e_id, 18, 60, 'Undergraduate (UG / Bachelor Degree)', 'Tamil Nadu', NULL, 'Minimum 50% in qualifying academic degree and teacher training course.'
WHERE @e_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM exam_eligibility_rules WHERE exam_id = @e_id);


INSERT INTO government_exams
    (exam_name, conducting_organization, description, government_level, state, qualification_required, application_deadline, exam_date, notification_url, application_url, official_source_url, status)
SELECT 'TNPSC Combined Technical Services Examination (Diploma & Degree Level) 2026', 'Tamil Nadu Public Service Commission (TNPSC)', 'Direct recruitment for technical posts including Junior Technical Officer, Draftsman, Surveyor, and Technical Assistants across State departments.', 'State', 'Tamil Nadu', 'Diploma or B.E./B.Tech in relevant Engineering branch', '2026-09-30', '2026-11-08', 'https://www.tnpsc.gov.in', 'https://www.tnpsc.gov.in', 'Tamil Nadu Public Service Commission', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_exams WHERE exam_name = 'TNPSC Combined Technical Services Examination (Diploma & Degree Level) 2026');

SET @e_id = (SELECT exam_id FROM government_exams WHERE exam_name = 'TNPSC Combined Technical Services Examination (Diploma & Degree Level) 2026');
INSERT INTO exam_eligibility_rules
    (exam_id, minimum_age, maximum_age, required_qualification, state_requirement, category_requirement, additional_requirements)
SELECT @e_id, 18, 34, 'Diploma / Certification', 'Tamil Nadu', NULL, 'Diploma or Degree in Civil, Mechanical, Architecture, or Computer Engineering. Relaxations for BC/MBC/SC/ST.'
WHERE @e_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM exam_eligibility_rules WHERE exam_id = @e_id);


INSERT INTO government_exams
    (exam_name, conducting_organization, description, government_level, state, qualification_required, application_deadline, exam_date, notification_url, application_url, official_source_url, status)
SELECT 'TN MRB Staff Nurse Recruitment Examination 2026', 'Medical Services Recruitment Board, Tamil Nadu (MRB)', 'Direct recruitment for Staff Nurse posts in Tamil Nadu Medical Subordinate Service in Government Hospitals and Primary Health Centers.', 'State', 'Tamil Nadu', 'Diploma in GNM or B.Sc. Nursing + TN Nurses Council Registration', '2026-10-31', '2026-12-06', 'https://www.mrb.tn.gov.in', 'https://www.mrb.tn.gov.in', 'Medical Services Recruitment Board Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_exams WHERE exam_name = 'TN MRB Staff Nurse Recruitment Examination 2026');

SET @e_id = (SELECT exam_id FROM government_exams WHERE exam_name = 'TN MRB Staff Nurse Recruitment Examination 2026');
INSERT INTO exam_eligibility_rules
    (exam_id, minimum_age, maximum_age, required_qualification, state_requirement, category_requirement, additional_requirements)
SELECT @e_id, 18, 42, 'Diploma / Certification', 'Tamil Nadu', NULL, 'Registered Nurse and Registered Midwife with Tamil Nadu Nurses and Midwives Council.'
WHERE @e_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM exam_eligibility_rules WHERE exam_id = @e_id);


INSERT INTO government_jobs
    (job_title, organization, department, government_level, state, location, category, total_vacancies, salary, application_deadline, official_application_url, official_source_url, status)
SELECT 'Assistant Engineer & Environmental Scientist', 'Tamil Nadu Pollution Control Board (TNPCB)', 'Environment, Climate Change and Forests Department, Tamil Nadu', 'State', 'Tamil Nadu', 'Chennai, Coimbatore, Madurai, Salem, Tiruchirappalli', 'Environment & Engineering', 120, 'Rs.37,700 - Rs.1,19,500 (Level 20)', '2026-10-25', 'https://tnpcb.gov.in', 'Tamil Nadu Pollution Control Board', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_jobs WHERE job_title = 'Assistant Engineer & Environmental Scientist');

SET @j_id = (SELECT job_id FROM government_jobs WHERE job_title = 'Assistant Engineer & Environmental Scientist');
INSERT INTO job_eligibility_rules
    (job_id, minimum_age, maximum_age, required_qualification, required_state, category_requirement, additional_requirements)
SELECT @j_id, 18, 35, 'Postgraduate (PG / Master Degree)', 'Tamil Nadu', NULL, 'M.E. / M.Tech in Environmental Engineering or Chemical / Civil, or M.Sc in Life Sciences for Environmental Scientist.'
WHERE @j_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM job_eligibility_rules WHERE job_id = @j_id);


INSERT INTO government_jobs
    (job_title, organization, department, government_level, state, location, category, total_vacancies, salary, application_deadline, official_application_url, official_source_url, status)
SELECT 'Executive & Managerial Cadre (Technical, Marketing, Dairy)', 'Tamil Nadu Co-operative Milk Producers'' Federation (AAVIN)', 'Animal Husbandry, Dairying and Fisheries Department, Tamil Nadu', 'State', 'Tamil Nadu', 'Aavin District Co-operative Milk Producers'' Unions Across Tamil Nadu', 'Dairy Science & Cooperative Management', 210, 'Rs.35,900 - Rs.1,13,500 (Pay Matrix Level 13)', '2026-11-10', 'https://aavin.tn.gov.in', 'AAVIN - Government of Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_jobs WHERE job_title = 'Executive & Managerial Cadre (Technical, Marketing, Dairy)');

SET @j_id = (SELECT job_id FROM government_jobs WHERE job_title = 'Executive & Managerial Cadre (Technical, Marketing, Dairy)');
INSERT INTO job_eligibility_rules
    (job_id, minimum_age, maximum_age, required_qualification, required_state, category_requirement, additional_requirements)
SELECT @j_id, 18, 35, 'Undergraduate (UG / Bachelor Degree)', 'Tamil Nadu', NULL, 'Degree in Dairy Technology, Food Technology, Veterinary Science, Engineering or MBA / Commerce.'
WHERE @j_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM job_eligibility_rules WHERE job_id = @j_id);


INSERT INTO government_jobs
    (job_title, organization, department, government_level, state, location, category, total_vacancies, salary, application_deadline, official_application_url, official_source_url, status)
SELECT 'Assistant Engineer & Junior Engineer (Civil / Mechanical)', 'Tamil Nadu Water Supply and Drainage Board (TWAD Board)', 'Municipal Administration and Water Supply Department, Tamil Nadu', 'State', 'Tamil Nadu', 'TWAD Head Office Chennai & District Divisions across Tamil Nadu', 'Civil & Public Health Engineering', 185, 'Rs.39,800 - Rs.1,26,500 (Level 18)', '2026-10-31', 'https://www.twadboard.tn.gov.in', 'TWAD Board, Government of Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_jobs WHERE job_title = 'Assistant Engineer & Junior Engineer (Civil / Mechanical)');

SET @j_id = (SELECT job_id FROM government_jobs WHERE job_title = 'Assistant Engineer & Junior Engineer (Civil / Mechanical)');
INSERT INTO job_eligibility_rules
    (job_id, minimum_age, maximum_age, required_qualification, required_state, category_requirement, additional_requirements)
SELECT @j_id, 18, 35, 'Undergraduate (UG / Bachelor Degree)', 'Tamil Nadu', NULL, 'B.E. / B.Tech in Civil or Mechanical Engineering from a recognized institution.'
WHERE @j_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM job_eligibility_rules WHERE job_id = @j_id);


INSERT INTO government_jobs
    (job_title, organization, department, government_level, state, location, category, total_vacancies, salary, application_deadline, official_application_url, official_source_url, status)
SELECT 'Pharmacist & Lab Technician Grade II', 'Medical Services Recruitment Board (MRB) / Health & Family Welfare', 'Health and Family Welfare Department, Government of Tamil Nadu', 'State', 'Tamil Nadu', 'Government Medical College Hospitals & ESI Dispensaries across Tamil Nadu', 'Pharmacy & Diagnostic Laboratory', 420, 'Rs.35,400 - Rs.1,12,400 (Level 11)', '2026-11-20', 'https://www.mrb.tn.gov.in', 'Medical Services Recruitment Board Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_jobs WHERE job_title = 'Pharmacist & Lab Technician Grade II');

SET @j_id = (SELECT job_id FROM government_jobs WHERE job_title = 'Pharmacist & Lab Technician Grade II');
INSERT INTO job_eligibility_rules
    (job_id, minimum_age, maximum_age, required_qualification, required_state, category_requirement, additional_requirements)
SELECT @j_id, 18, 42, 'Diploma / Certification', 'Tamil Nadu', NULL, 'Diploma in Pharmacy (D.Pharm) or B.Pharm registered with Tamil Nadu Pharmacy Council, or DMLT.'
WHERE @j_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM job_eligibility_rules WHERE job_id = @j_id);


INSERT INTO government_jobs
    (job_title, organization, department, government_level, state, location, category, total_vacancies, salary, application_deadline, official_application_url, official_source_url, status)
SELECT 'Field Assistant & Wireman / Junior Assistant (Accounts)', 'Tamil Nadu Generation and Distribution Corporation (TANGEDCO)', 'Energy Department, Government of Tamil Nadu', 'State', 'Tamil Nadu', 'All Electricity Distribution Circles across Tamil Nadu', 'Electrical Maintenance & Accounts Administration', 850, 'Rs.19,500 - Rs.62,000 (Level 3)', '2026-10-18', 'https://www.tnebltd.gov.in', 'TANGEDCO, Tamil Nadu', 'Active'
WHERE NOT EXISTS (SELECT 1 FROM government_jobs WHERE job_title = 'Field Assistant & Wireman / Junior Assistant (Accounts)');

SET @j_id = (SELECT job_id FROM government_jobs WHERE job_title = 'Field Assistant & Wireman / Junior Assistant (Accounts)');
INSERT INTO job_eligibility_rules
    (job_id, minimum_age, maximum_age, required_qualification, required_state, category_requirement, additional_requirements)
SELECT @j_id, 18, 35, 'ITI (Industrial Training)', 'Tamil Nadu', NULL, 'National Trade Certificate (NTC) / National Apprenticeship Certificate (NAC) in Electrician / Wireman trade, or B.Com for Accounts.'
WHERE @j_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM job_eligibility_rules WHERE job_id = @j_id);
