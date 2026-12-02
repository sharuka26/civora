# Script defining 66 additional exams (37-102) and 64 additional jobs (39-102)

NEW_EXAMS = [
    {
        "id": 37,
        "title": "TNPSC Combined Technical Services Examination (Diploma / ITI Level)",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Recruits Junior Technical Officers, Draughtsman, and Overseers across Public Works Department, Highways, and Rural Development.",
        "qualification": "Diploma in Civil / Mechanical / Electrical Engineering or ITI Draughtsman",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-20", "exam_date": "2027-01-24",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 38,
        "title": "TNPSC Assistant Director of Industrial Safety and Health",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Direct recruitment of inspection officers for ensuring industrial safety standards across factories in Tamil Nadu.",
        "qualification": "B.E / B.Tech in Mechanical, Electrical, or Chemical Engineering",
        "min_age": 21, "max_age": 37, "deadline": "2026-11-28", "exam_date": "2027-02-14",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 39,
        "title": "TNPSC Assistant Section Officer (ASO) in Secretariat & Law Department",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Prestigious administrative officers in Fort St. George Secretariat, Tamil Nadu Legislative Assembly, and Law Department.",
        "qualification": "Bachelor's Degree in Arts / Science / Commerce or B.L (for Law ASO)",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-05", "exam_date": "2027-02-28",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 40,
        "title": "TNPSC Assistant Agricultural Officer (AAO) Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Field-level extension officers providing agronomy guidance, seeds, and farm machinery support to ryots in Tamil Nadu.",
        "qualification": "Diploma in Agriculture (2 years course from recognized institution / TNAU)",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-15", "exam_date": "2027-01-10",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 41,
        "title": "TNPSC Assistant Horticultural Officer (AHO) Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Direct recruitment of officers advising farmers on fruit, vegetable, flower cultivation, and greenhouse subsidies.",
        "qualification": "Diploma in Horticulture from TNAU or recognized State Horticultural Institutes",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-18", "exam_date": "2027-01-17",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 42,
        "title": "TNPSC Veterinary Assistant Surgeon (VAS) Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Recruitment of veterinary doctors for dispensaries and hospitals under Animal Husbandry Department.",
        "qualification": "B.V.Sc & A.H (Bachelor of Veterinary Science & Animal Husbandry) and Registration in TNVC",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-10", "exam_date": "2027-02-21",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 43,
        "title": "TNPSC Assistant Geologist in Ground Water & Mines Department",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Hydrogeological surveying, ground water exploration, and mineral regulation across Tamil Nadu.",
        "qualification": "M.Sc in Geology / Applied Geology from a recognized university",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-25", "exam_date": "2027-02-07",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 44,
        "title": "TNPSC District Educational Officer (DEO) Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Inspects and supervises high and higher secondary schools across educational districts in Tamil Nadu.",
        "qualification": "Master's Degree in Arts/Science with B.Ed degree and minimum teaching experience",
        "min_age": 21, "max_age": 42, "deadline": "2026-12-18", "exam_date": "2027-03-07",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 45,
        "title": "TNPSC Sub-Inspector of Fisheries Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Supervises coastal fishing regulations, marine licensing, and inland fish breeding centres.",
        "qualification": "Diploma in Fisheries Technology or B.Sc in Zoology / Fisheries Science",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-30", "exam_date": "2027-01-31",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 46,
        "title": "TNPSC Motor Vehicle Inspector Grade-II Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Vehicle fitness certification, driving tests, and road safety enforcement under Home (Transport) Department.",
        "qualification": "Diploma in Automobile / Mechanical Engineering with Heavy Driving Licence",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-08", "exam_date": "2027-02-15",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 47,
        "title": "TNPSC Assistant Public Prosecutor Grade-II Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Prosecutes criminal cases on behalf of the State in Judicial Magistrate Courts across Tamil Nadu.",
        "qualification": "Degree in Law (B.L / LL.B) with active bar enrollment and practice",
        "min_age": 21, "max_age": 39, "deadline": "2026-12-15", "exam_date": "2027-03-14",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 48,
        "title": "TNPSC Tourist Officer Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Promotes tourist circuits, heritage monuments, and eco-tourism projects under Tourism Department.",
        "qualification": "Postgraduate Degree in Tourism, Travel Management, Arts or Humanities",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-20", "exam_date": "2027-03-21",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 49,
        "title": "TNPSC Child Development Project Officer (CDPO) Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Manages Integrated Child Development Services (ICDS) and Anganwadi centres across blocks in Tamil Nadu.",
        "qualification": "Degree in Nutrition, Home Science, or Social Work (Female Candidates preferred)",
        "min_age": 21, "max_age": 37, "deadline": "2026-11-22", "exam_date": "2027-01-25",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 50,
        "title": "TNPSC Assistant Director of Town and Country Planning",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Urban master planning, zoning regulations, and infrastructure master layouts in DTCP.",
        "qualification": "Postgraduate Degree in Town Planning or B.E (Civil) / B.Arch",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-12", "exam_date": "2027-02-27",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 51,
        "title": "TNPSC Archaeological Officer Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Excavation, epigraphy translation, and preservation of ancient Tamil heritage monuments.",
        "qualification": "Master's Degree in Tamil, Archaeology, History, or Epigraphy",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-02", "exam_date": "2027-02-18",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 52,
        "title": "TNPSC Assistant Director of Statistics Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Formulates socioeconomic surveys, crop estimations, and price index calculations in Economics & Statistics Dept.",
        "qualification": "Postgraduate Degree in Statistics, Mathematics, or Economics",
        "min_age": 21, "max_age": 37, "deadline": "2026-11-26", "exam_date": "2027-02-11",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 53,
        "title": "TNPSC Statistical Inspector Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Field data collection on agricultural yields and market prices across districts.",
        "qualification": "Degree in Statistics or Mathematics with Statistics as allied subject",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-16", "exam_date": "2027-01-18",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 54,
        "title": "TNPSC Junior Scientific Officer in Forensic Sciences Department",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Chemical, ballistic, and DNA analysis of criminal evidence in State Forensic Science Labs.",
        "qualification": "M.Sc in Forensic Science, Chemistry, Biology, Physics, or Bio-Chemistry",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-14", "exam_date": "2027-03-05",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 55,
        "title": "TNPSC Librarian and Information Assistant in Tamil Nadu Public Library Service",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Cataloguing, reader services, and digital archival management in Connemara and District Central Libraries.",
        "qualification": "Bachelor's Degree in Library and Information Science (B.L.I.S)",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-06", "exam_date": "2027-02-22",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 56,
        "title": "TNPSC Assistant Director of Handlooms and Textiles",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Supervises cooperative weaving societies, export promotion, and modern design interventions.",
        "qualification": "Degree in Textile Technology / Handloom Technology or M.Com / M.A with Economics",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-19", "exam_date": "2027-03-12",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 57,
        "title": "TNPSC Assistant Curator in Government Museum",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Preservation of bronze idols, numismatics, and natural history specimens in Egmore and District Museums.",
        "qualification": "M.A in History, Ancient History, Archaeology, or Anthropology",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-22", "exam_date": "2027-03-18",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 58,
        "title": "TNPSC Accounts Officer Class-III in Tamil Nadu Treasuries & Accounts",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Government treasury audit, bill clearance, and pension disbursement across districts.",
        "qualification": "CA (Chartered Accountant) or ICWA / CMA (Cost Accountant)",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-28", "exam_date": "2027-03-25",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 59,
        "title": "TNPSC Jailor in Tamil Nadu Prisons Subordinate Service",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Custodial administration, inmate rehabilitation, and prison vocational workshops in Central Prisons.",
        "qualification": "Any Bachelor's Degree with prescribed physical standards",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-24", "exam_date": "2027-01-28",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 60,
        "title": "TNPSC Assistant Jailor (Men and Women) Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Direct recruitment of Assistant Jailors across Sub-Jails, Special Prisons for Women, and Borstal Schools.",
        "qualification": "Any Bachelor's Degree from a recognized University",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-21", "exam_date": "2027-01-26",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 61,
        "title": "TRB Graduate Teacher / Block Resource Teacher (BRTE) Examination",
        "organization": "Teachers Recruitment Board (TRB)",
        "description": "Recruits Middle School (Classes 6 to 8) B.T. Assistant teachers across Tamil Nadu Government Schools.",
        "qualification": "Bachelor's Degree in concerned subject + B.Ed + TNTET Paper-II pass",
        "min_age": 18, "max_age": 53, "deadline": "2026-11-10", "exam_date": "2026-12-28",
        "source_url": "https://trb.tn.gov.in", "apply_url": "https://trb.tn.gov.in"
    },
    {
        "id": 62,
        "title": "TRB Secondary Grade Teacher (SGT) Direct Recruitment Examination",
        "organization": "Teachers Recruitment Board (TRB)",
        "description": "Direct recruitment of Primary School (Classes 1 to 5) teachers in School Education and Elementary Education.",
        "qualification": "HSC (12th) + Diploma in Elementary Education (D.El.Ed) + TNTET Paper-I pass",
        "min_age": 18, "max_age": 53, "deadline": "2026-11-08", "exam_date": "2026-12-20",
        "source_url": "https://trb.tn.gov.in", "apply_url": "https://trb.tn.gov.in"
    },
    {
        "id": 63,
        "title": "TRB Special Teacher (Music, Craft, Art, Physical Education) Examination",
        "organization": "Teachers Recruitment Board (TRB)",
        "description": "Specialist instructors in Drawing, Music, Sewing, and Physical Education in Government Schools.",
        "qualification": "SSLC / HSC + Technical Teacher Certificate (TTC) or Diploma in Fine Arts / Physical Education",
        "min_age": 18, "max_age": 53, "deadline": "2026-12-04", "exam_date": "2027-02-05",
        "source_url": "https://trb.tn.gov.in", "apply_url": "https://trb.tn.gov.in"
    },
    {
        "id": 64,
        "title": "TRB Lecturers in Government Polytechnic Colleges",
        "organization": "Teachers Recruitment Board (TRB)",
        "description": "Faculty recruitment across Civil, Mechanical, EEE, ECE, Computer Science, and Automobile disciplines.",
        "qualification": "First Class Bachelor's Degree in appropriate branch of Engineering (B.E / B.Tech)",
        "min_age": 21, "max_age": 57, "deadline": "2026-12-16", "exam_date": "2027-02-28",
        "source_url": "https://trb.tn.gov.in", "apply_url": "https://trb.tn.gov.in"
    },
    {
        "id": 65,
        "title": "TRB Assistant Professors in Government Arts and Science Colleges",
        "organization": "Teachers Recruitment Board (TRB)",
        "description": "College faculty in Tamil, English, Maths, Physics, Chemistry, Commerce, Economics, and Computer Science.",
        "qualification": "Master's Degree (55%+) with UGC NET / TNSET or Ph.D in concerned subject",
        "min_age": 22, "max_age": 57, "deadline": "2026-12-30", "exam_date": "2027-03-20",
        "source_url": "https://trb.tn.gov.in", "apply_url": "https://trb.tn.gov.in"
    },
    {
        "id": 66,
        "title": "TRB Assistant Professors in Government Engineering Colleges",
        "organization": "Teachers Recruitment Board (TRB)",
        "description": "Recruits faculty for Government Engineering Colleges (GCE Salem, Tirunelveli, Bargur, Thanjavur, Bodinayakkanur).",
        "qualification": "B.E / B.Tech and M.E / M.Tech in relevant branch of Engineering with First Class",
        "min_age": 22, "max_age": 57, "deadline": "2027-01-05", "exam_date": "2027-03-28",
        "source_url": "https://trb.tn.gov.in", "apply_url": "https://trb.tn.gov.in"
    },
    {
        "id": 67,
        "title": "TRB Assistant Professors in Government Colleges of Education",
        "organization": "Teachers Recruitment Board (TRB)",
        "description": "Teacher educators in Pedagogical disciplines across Government B.Ed Training Colleges.",
        "qualification": "Postgraduate Degree in Sciences/Humanities + M.Ed (55%+) + NET/SET/Ph.D in Education",
        "min_age": 22, "max_age": 57, "deadline": "2027-01-10", "exam_date": "2027-04-04",
        "source_url": "https://trb.tn.gov.in", "apply_url": "https://trb.tn.gov.in"
    },
    {
        "id": 68,
        "title": "TRB Senior Lecturer / Lecturer in SCERT and DIETs",
        "organization": "Teachers Recruitment Board (TRB)",
        "description": "Academic faculty for State Council of Educational Research and Training and District Institutes of Education and Training.",
        "qualification": "Master's Degree in School subject + M.Ed with minimum 55% marks",
        "min_age": 22, "max_age": 57, "deadline": "2027-01-15", "exam_date": "2027-04-11",
        "source_url": "https://trb.tn.gov.in", "apply_url": "https://trb.tn.gov.in"
    },
    {
        "id": 69,
        "title": "TNUSRB Sub-Inspector of Police (Finger Print) Examination",
        "organization": "Tamil Nadu Uniformed Services Recruitment Board (TNUSRB)",
        "description": "Scientific crime scene investigation and biometric evidence analysis under Single Digit Fingerprint Bureau.",
        "qualification": "Degree in Science (Physics, Chemistry, or Mathematics) from a recognized University",
        "min_age": 20, "max_age": 32, "deadline": "2026-11-28", "exam_date": "2027-01-24",
        "source_url": "https://www.tnusrb.tn.gov.in", "apply_url": "https://www.tnusrb.tn.gov.in"
    },
    {
        "id": 70,
        "title": "TNUSRB Sub-Inspector of Police (Technical - Wireless) Examination",
        "organization": "Tamil Nadu Uniformed Services Recruitment Board (TNUSRB)",
        "description": "Police telecommunications, wireless VHF/UHF repeater networks, and cyber command room infrastructure.",
        "qualification": "Diploma in Electronics and Communication Engineering (ECE) or B.E / B.Tech in ECE/EEE",
        "min_age": 20, "max_age": 32, "deadline": "2026-12-02", "exam_date": "2027-01-30",
        "source_url": "https://www.tnusrb.tn.gov.in", "apply_url": "https://www.tnusrb.tn.gov.in"
    },
    {
        "id": 71,
        "title": "TNUSRB Station Officer in Fire and Rescue Services Department",
        "organization": "Tamil Nadu Uniformed Services Recruitment Board (TNUSRB)",
        "description": "Commanding officer of fire stations responsible for firefighting operations, disaster mitigation, and safety audits.",
        "qualification": "Bachelor's Degree in Science with prescribed physical measurements and physical efficiency test",
        "min_age": 20, "max_age": 32, "deadline": "2026-12-08", "exam_date": "2027-02-08",
        "source_url": "https://www.tnusrb.tn.gov.in", "apply_url": "https://www.tnusrb.tn.gov.in"
    },
    {
        "id": 72,
        "title": "TNUSRB Junior Jailor and Sub-Jailor Direct Recruitment",
        "organization": "Tamil Nadu Uniformed Services Recruitment Board (TNUSRB)",
        "description": "Supervises sub-jails, security cordons, and prisoner reformatory duties across Tamil Nadu.",
        "qualification": "Any Bachelor's Degree from a recognized University",
        "min_age": 18, "max_age": 32, "deadline": "2026-12-14", "exam_date": "2027-02-16",
        "source_url": "https://www.tnusrb.tn.gov.in", "apply_url": "https://www.tnusrb.tn.gov.in"
    },
    {
        "id": 73,
        "title": "TNUSRB Special Armed Police (SAP) Constable Examination",
        "organization": "Tamil Nadu Uniformed Services Recruitment Board (TNUSRB)",
        "description": "Battalion armed security, VIP escort, anti-riot operations, and law and order support.",
        "qualification": "SSLC (10th standard) pass with Tamil as one of the subjects",
        "min_age": 18, "max_age": 26, "deadline": "2026-11-18", "exam_date": "2027-01-10",
        "source_url": "https://www.tnusrb.tn.gov.in", "apply_url": "https://www.tnusrb.tn.gov.in"
    },
    {
        "id": 74,
        "title": "MRB Assistant Surgeon (General) Direct Recruitment",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Recruits medical officers for Primary Health Centres (PHCs) and Taluk Headquarters Hospitals.",
        "qualification": "MBBS Degree and Registration with the Tamil Nadu Medical Council",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-20", "exam_date": "2026-12-22",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 75,
        "title": "MRB Assistant Surgeon (Dental) Examination",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Dental surgeons across Government Hospitals and Medical College dispensaries.",
        "qualification": "BDS Degree and Registration with Tamil Nadu Dental Council",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-24", "exam_date": "2026-12-27",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 76,
        "title": "MRB Staff Nurse (Special Newborn Care Unit / Maternal Health)",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Staff nurses in ICU, dialysis, maternal delivery wards, and pediatric ICUs across Tamil Nadu.",
        "qualification": "Diploma in General Nursing & Midwifery (GNM) or B.Sc (Nursing) registered with TNC",
        "min_age": 18, "max_age": 59, "deadline": "2026-11-12", "exam_date": "2026-12-18",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 77,
        "title": "MRB Pharmacist in Tamil Nadu Medical Subordinate Service",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Dispensing medicines, inventory control, and drug storage in Government Medical Colleges and Hospitals.",
        "qualification": "Diploma in Pharmacy (D.Pharm) or Bachelor of Pharmacy (B.Pharm) registered in TNPC",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-16", "exam_date": "2026-12-29",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 78,
        "title": "MRB Lab Technician Grade-II in Government Medical Colleges",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Pathology, microbiology, and biochemistry clinical diagnostics in state healthcare labs.",
        "qualification": "Certificate in Medical Laboratory Technology (CMLT / DMLT) from recognized institution",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-22", "exam_date": "2027-01-08",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 79,
        "title": "MRB Radiographer in Government Hospitals",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Operating X-ray, CT-Scan, and MRI diagnostic machines in government hospitals.",
        "qualification": "Diploma in Radio Diagnosis Technology (DRT) or Certified Radiological Assistant (CRA)",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-28", "exam_date": "2027-01-14",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 80,
        "title": "MRB Ophthalmic Assistant Examination",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Eye vision screening, refractive error correction, and cataract detection in community health centres.",
        "qualification": "Diploma in Optometry or Ophthalmic Assistance (2 years course)",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-05", "exam_date": "2027-01-20",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 81,
        "title": "MRB Therapeutic Assistant (Siddha, Ayurveda, Unani, Naturopathy)",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Panchakarma and traditional herbal external therapies in AYUSH wings of government hospitals.",
        "qualification": "Diploma in Nursing Therapy (Siddha / Ayurveda / Naturopathy)",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-10", "exam_date": "2027-01-28",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 82,
        "title": "MRB Village Health Nurse (VHN) / Auxiliary Nurse Midwife (ANM)",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Grassroots maternal healthcare, immunization tracking (PICME portal), and infant nutrition in sub-centres.",
        "qualification": "HSC (12th) + ANM / Multi-Purpose Health Worker (Female) Certificate registered in TNC",
        "min_age": 18, "max_age": 42, "deadline": "2026-11-14", "exam_date": "2026-12-21",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 83,
        "title": "MRB Health Inspector Grade-II in Public Health & Preventive Medicine",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Vector-borne disease surveillance (Dengue, Malaria), water sanitation checks, and epidemic prevention.",
        "qualification": "HSC (12th with Biology/Botany) + Sanitary Inspector Diploma Certificate",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-19", "exam_date": "2027-01-05",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 84,
        "title": "TNFUSRC Forest Guard with Driving Licence Examination",
        "organization": "Tamil Nadu Forest Uniformed Services Recruitment Committee (TNFUSRC)",
        "description": "Forest patrolling, driving anti-poaching patrol jeeps, and rapid response units in reserve forests.",
        "qualification": "HSC (12th standard) pass with valid Light / Heavy Motor Vehicle Driving Licence",
        "min_age": 21, "max_age": 32, "deadline": "2026-11-26", "exam_date": "2027-01-16",
        "source_url": "https://www.forests.tn.gov.in", "apply_url": "https://www.forests.tn.gov.in"
    },
    {
        "id": 85,
        "title": "TNFUSRC Forest Watcher Examination",
        "organization": "Tamil Nadu Forest Uniformed Services Recruitment Committee (TNFUSRC)",
        "description": "On-foot forest boundary surveillance, elephant corridor monitoring, and forest fire suppression.",
        "qualification": "SSLC (10th standard) pass with physical walking endurance test (25 km for men, 16 km for women)",
        "min_age": 21, "max_age": 32, "deadline": "2026-11-20", "exam_date": "2027-01-09",
        "source_url": "https://www.forests.tn.gov.in", "apply_url": "https://www.forests.tn.gov.in"
    },
    {
        "id": 86,
        "title": "TNFUSRC Forester Examination",
        "organization": "Tamil Nadu Forest Uniformed Services Recruitment Committee (TNFUSRC)",
        "description": "Section in-charge officer managing forest plantations, wildlife crime prevention, and checkposts.",
        "qualification": "Bachelor's Degree in Forestry, Botany, Zoology, Physics, Chemistry, Maths, Agriculture or Engineering",
        "min_age": 21, "max_age": 32, "deadline": "2026-12-04", "exam_date": "2027-01-30",
        "source_url": "https://www.forests.tn.gov.in", "apply_url": "https://www.forests.tn.gov.in"
    },
    {
        "id": 87,
        "title": "TNFUSRC Forest Apprentice Examination",
        "organization": "Tamil Nadu Forest Uniformed Services Recruitment Committee (TNFUSRC)",
        "description": "Executive level forest officers undergoing 2-year forestry diploma academy training at Coimbatore/Dehradun.",
        "qualification": "Bachelor's Degree in Forestry, Agriculture, Horticulture, Engineering, or Natural Sciences",
        "min_age": 18, "max_age": 32, "deadline": "2026-12-15", "exam_date": "2027-02-20",
        "source_url": "https://www.forests.tn.gov.in", "apply_url": "https://www.forests.tn.gov.in"
    },
    {
        "id": 88,
        "title": "Tamil Nadu Cooperative Central Bank Assistant Recruitment Examination",
        "organization": "District Recruitment Bureau for Cooperatives (DRB)",
        "description": "Direct recruitment of banking assistants across 23 District Central Cooperative Banks (DCCBs) in Tamil Nadu.",
        "qualification": "Any Bachelor's Degree + Cooperative Training Course (or B.Com with Co-operation)",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-15", "exam_date": "2026-12-24",
        "source_url": "https://www.drbtamilnadu.net", "apply_url": "https://www.drbtamilnadu.net"
    },
    {
        "id": 89,
        "title": "Tamil Nadu State Apex Cooperative Bank Assistant & Clerk Exam",
        "organization": "District Recruitment Bureau for Cooperatives (DRB)",
        "description": "Clerical and customer desk officers at TNSC Bank Head Office, Chennai and regional branches.",
        "qualification": "Any Graduation degree with basic computer proficiency and cooperative management diploma",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-23", "exam_date": "2027-01-07",
        "source_url": "https://www.tnscbank.com", "apply_url": "https://www.drbtamilnadu.net"
    },
    {
        "id": 90,
        "title": "Tamil Nadu State Eligibility Test (TNSET) for Assistant Professorship",
        "organization": "Manonmaniam Sundaranar University / Higher Education Department",
        "description": "State certification examination conferring eligibility for Assistant Professor posts in colleges and universities.",
        "qualification": "Master's Degree (M.A, M.Sc, M.Com, M.Ed, M.P.Ed, MCA) with minimum 55% marks",
        "min_age": 21, "max_age": 60, "deadline": "2026-11-18", "exam_date": "2027-01-12",
        "source_url": "https://msutnset.com", "apply_url": "https://msutnset.com"
    },
    {
        "id": 91,
        "title": "High Court of Madras Personal Assistant to Judges Examination",
        "organization": "High Court of Madras Recruitment Cell",
        "description": "Confidential stenographic assistance to Hon'ble Judges of High Court at Chennai and Madurai Bench.",
        "qualification": "Any Bachelor's Degree + High Speed Shorthand in English and Tamil (120 wpm / 90 wpm)",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-05", "exam_date": "2027-02-06",
        "source_url": "https://www.hcmadras.tn.nic.in", "apply_url": "https://www.hcmadras.tn.nic.in"
    },
    {
        "id": 92,
        "title": "High Court of Madras Reader / Examiner Examination",
        "organization": "High Court of Madras Recruitment Cell",
        "description": "Case record examination, judicial certified copy verification in Principal Seat and Subordinate Courts.",
        "qualification": "Any Bachelor's Degree in Arts, Science, Commerce or Law",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-27", "exam_date": "2027-01-23",
        "source_url": "https://www.hcmadras.tn.nic.in", "apply_url": "https://www.hcmadras.tn.nic.in"
    },
    {
        "id": 93,
        "title": "High Court of Madras Bailiff and Computer Operator Examination",
        "organization": "High Court of Madras Recruitment Cell",
        "description": "Summons service, execution of warrants, court computerized case tracking across district judiciary.",
        "qualification": "HSC (12th standard) pass or Any Degree with Typewriting and Computer Certificate",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-22", "exam_date": "2027-01-16",
        "source_url": "https://www.hcmadras.tn.nic.in", "apply_url": "https://www.hcmadras.tn.nic.in"
    },
    {
        "id": 94,
        "title": "Tamil Nadu Civil Judge Preliminary and Main Examination (TNSJS)",
        "organization": "Tamil Nadu Public Service Commission & High Court of Madras",
        "description": "Direct recruitment of Judicial Magistrates and District Munsifs in Tamil Nadu State Judicial Service.",
        "qualification": "Degree in Law (B.L / LL.B) recognized by Bar Council of India with active practice or fresh law graduate",
        "min_age": 22, "max_age": 37, "deadline": "2026-12-20", "exam_date": "2027-03-01",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 95,
        "title": "Tamil Nadu Boiler Inspector Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Pressure vessel certification, thermal boiler steam tests across factories and power stations.",
        "qualification": "Degree in Mechanical Engineering with certified Boiler Operation Engineering (BOE) credential",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-11", "exam_date": "2027-02-23",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 96,
        "title": "Tamil Nadu Labour Inspector Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Inspects minimum wages, factory working hours, occupational safety, and gratuity compliance.",
        "qualification": "Any Bachelor's Degree; preference for Degree in Labour Law / Social Work",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-07", "exam_date": "2027-02-14",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 97,
        "title": "Tamil Nadu Fireman and Fireman Driver Examination",
        "organization": "Tamil Nadu Uniformed Services Recruitment Board (TNUSRB)",
        "description": "Direct firefighting operations, chemical spill management, and heavy emergency tender vehicle driving.",
        "qualification": "SSLC (10th standard) pass with valid heavy driving licence for drivers",
        "min_age": 18, "max_age": 26, "deadline": "2026-11-20", "exam_date": "2027-01-11",
        "source_url": "https://www.tnusrb.tn.gov.in", "apply_url": "https://www.tnusrb.tn.gov.in"
    },
    {
        "id": 98,
        "title": "Tamil Nadu Drug Inspector Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Pharma manufacturing audits, medical shop licenses, and spurious medicine seizure under Drugs Control Dept.",
        "qualification": "Degree in Pharmacy (B.Pharm) or Pharmaceutical Sciences / Medicine with specialization in Clinical Pharmacology",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-18", "exam_date": "2027-03-06",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 99,
        "title": "Tamil Nadu Food Safety Officer Examination",
        "organization": "Medical Services Recruitment Board (MRB)",
        "description": "Inspects food processing units, hotels, and markets under FSSAI regulations and Food Safety Dept.",
        "qualification": "Degree in Food Technology, Dairy Technology, Biotechnology, Agriculture, or Master's in Chemistry",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-03", "exam_date": "2027-02-04",
        "source_url": "https://www.mrb.tn.gov.in", "apply_url": "https://www.mrb.tn.gov.in"
    },
    {
        "id": 100,
        "title": "Tamil Nadu Dairy Extension Officer Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Promotes modern cattle breeding, clean milk harvesting, and dairy chilling co-ops under Dairy Development Dept.",
        "qualification": "Degree in Dairy Technology / Animal Husbandry / Agriculture",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-09", "exam_date": "2027-02-12",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 101,
        "title": "Tamil Nadu Sericulture Inspector Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Silkworm egg production, mulberry cultivation assistance, and silk cocoon auction monitoring.",
        "qualification": "B.Sc in Sericulture, Agriculture, Zoology, or Botany",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-16", "exam_date": "2027-02-25",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    },
    {
        "id": 102,
        "title": "Tamil Nadu Port Officer Examination",
        "organization": "Tamil Nadu Public Service Commission (TNPSC)",
        "description": "Harbour marine traffic, cargo handling, and non-major port operations under Tamil Nadu Maritime Board.",
        "qualification": "Certificate of Competency as Master of a Foreign-going Ship (Ministry of Shipping) or B.E Marine",
        "min_age": 25, "max_age": 42, "deadline": "2026-12-25", "exam_date": "2027-03-15",
        "source_url": "https://www.tnpsc.gov.in", "apply_url": "https://apply.tnpscexams.in"
    }
]

NEW_JOBS = [
    {
        "id": 39,
        "title": "TANGEDCO Junior Engineer (Electrical) Grade-II",
        "organization": "TANGEDCO / TNEB", "department": "Energy Department", "category": "Technical / Electrical",
        "vacancies": 350, "salary": "Rs. 35,400 - 1,12,400 (Level 11)",
        "qualification": "Diploma in Electrical and Electronics Engineering (EEE)",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-25",
        "source_url": "https://www.tnebltd.gov.in", "apply_url": "https://www.tnebltd.gov.in"
    },
    {
        "id": 40,
        "title": "TANGEDCO Junior Engineer (Mechanical) Grade-II",
        "organization": "TANGEDCO / TNEB", "department": "Energy Department", "category": "Technical / Mechanical",
        "vacancies": 120, "salary": "Rs. 35,400 - 1,12,400 (Level 11)",
        "qualification": "Diploma in Mechanical Engineering",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-25",
        "source_url": "https://www.tnebltd.gov.in", "apply_url": "https://www.tnebltd.gov.in"
    },
    {
        "id": 41,
        "title": "TANGEDCO Junior Engineer (Civil) Grade-II",
        "organization": "TANGEDCO / TNEB", "department": "Energy Department", "category": "Technical / Civil",
        "vacancies": 80, "salary": "Rs. 35,400 - 1,12,400 (Level 11)",
        "qualification": "Diploma in Civil Engineering",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-25",
        "source_url": "https://www.tnebltd.gov.in", "apply_url": "https://www.tnebltd.gov.in"
    },
    {
        "id": 42,
        "title": "TANGEDCO Assistant Accounts Officer (AAO)",
        "organization": "TANGEDCO / TNEB", "department": "Finance & Accounts", "category": "Finance / Accounts",
        "vacancies": 65, "salary": "Rs. 39,800 - 1,26,500 (Level 13)",
        "qualification": "CA (Inter) / CMA (Inter) or M.Com with First Class",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-05",
        "source_url": "https://www.tnebltd.gov.in", "apply_url": "https://www.tnebltd.gov.in"
    },
    {
        "id": 43,
        "title": "TANGEDCO Junior Chemist in Thermal Power Stations",
        "organization": "TANGEDCO / TNEB", "department": "Thermal Generation", "category": "Chemical / Laboratory",
        "vacancies": 45, "salary": "Rs. 35,900 - 1,13,500 (Level 11)",
        "qualification": "M.Sc in Chemistry / Applied Chemistry from recognized University",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-02",
        "source_url": "https://www.tnebltd.gov.in", "apply_url": "https://www.tnebltd.gov.in"
    },
    {
        "id": 44,
        "title": "TANGEDCO Storekeeper Grade-II",
        "organization": "TANGEDCO / TNEB", "department": "Material Management", "category": "Logistics / Stores",
        "vacancies": 90, "salary": "Rs. 20,000 - 63,600 (Level 5)",
        "qualification": "Degree in Commerce / Science or Diploma in Engineering with Store Experience",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-30",
        "source_url": "https://www.tnebltd.gov.in", "apply_url": "https://www.tnebltd.gov.in"
    },
    {
        "id": 45,
        "title": "TANGEDCO Assessor (Meter Reader / Billing Clerk)",
        "organization": "TANGEDCO / TNEB", "department": "Distribution Circles", "category": "Clerical / Meter Reading",
        "vacancies": 450, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "Degree in Commerce (B.Com) or Any Degree with basic mathematics",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-20",
        "source_url": "https://www.tnebltd.gov.in", "apply_url": "https://www.tnebltd.gov.in"
    },
    {
        "id": 46,
        "title": "TANGEDCO Typist and Steno-Typist in Head Office",
        "organization": "TANGEDCO / TNEB", "department": "Secretariat Branch", "category": "Secretarial / Clerical",
        "vacancies": 130, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "HSC (12th) or Degree + Typewriting English & Tamil (Senior Grade)",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-22",
        "source_url": "https://www.tnebltd.gov.in", "apply_url": "https://www.tnebltd.gov.in"
    },
    {
        "id": 47,
        "title": "AAVIN Senior Factory Assistant in Dairies across Tamil Nadu",
        "organization": "AAVIN / TCMPF", "department": "Dairy Production", "category": "Dairy / Manufacturing",
        "vacancies": 220, "salary": "Rs. 15,700 - 50,000 (Level 1)",
        "qualification": "HSC (12th) pass or ITI in Fitter / Electrician / Refrigeration",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-18",
        "source_url": "https://aavin.tn.gov.in", "apply_url": "https://aavin.tn.gov.in"
    },
    {
        "id": 48,
        "title": "AAVIN Technician (Refrigeration / Electrical)",
        "organization": "AAVIN / TCMPF", "department": "Plant Maintenance", "category": "Technical / Maintenance",
        "vacancies": 75, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "ITI or Diploma in Refrigeration & Air Conditioning / Electrical Engineering",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-20",
        "source_url": "https://aavin.tn.gov.in", "apply_url": "https://aavin.tn.gov.in"
    },
    {
        "id": 49,
        "title": "AAVIN Executive (Dairy / Marketing / Quality Control)",
        "organization": "AAVIN / TCMPF", "department": "Marketing & Quality Control", "category": "Management / Quality",
        "vacancies": 60, "salary": "Rs. 20,600 - 65,500 (Level 10)",
        "qualification": "Postgraduate Degree in Dairy Technology / MBA (Marketing) or M.Sc Chemistry",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-28",
        "source_url": "https://aavin.tn.gov.in", "apply_url": "https://aavin.tn.gov.in"
    },
    {
        "id": 50,
        "title": "AAVIN Deputy Manager (Dairying)",
        "organization": "AAVIN / TCMPF", "department": "Operations", "category": "Management / Dairy",
        "vacancies": 30, "salary": "Rs. 35,900 - 1,13,500 (Level 13)",
        "qualification": "B.Tech in Food / Dairy Technology or B.V.Sc & A.H",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-05",
        "source_url": "https://aavin.tn.gov.in", "apply_url": "https://aavin.tn.gov.in"
    },
    {
        "id": 51,
        "title": "AAVIN Extension Officer in District Milk Cooperative Unions",
        "organization": "AAVIN / TCMPF", "department": "Procurement & Extension", "category": "Field Extension",
        "vacancies": 85, "salary": "Rs. 20,600 - 65,500 (Level 10)",
        "qualification": "Any Bachelor's Degree with Cooperative Training Certificate (IDD / BCD)",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-24",
        "source_url": "https://aavin.tn.gov.in", "apply_url": "https://aavin.tn.gov.in"
    },
    {
        "id": 52,
        "title": "AAVIN Driver and Heavy Vehicle Operator",
        "organization": "AAVIN / TCMPF", "department": "Logistics & Milk Transport", "category": "Transport / Logistics",
        "vacancies": 110, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "8th / 10th standard pass with valid Heavy Transport Vehicle Driving Licence",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-15",
        "source_url": "https://aavin.tn.gov.in", "apply_url": "https://aavin.tn.gov.in"
    },
    {
        "id": 53,
        "title": "TNSTC Heavy Passenger Motor Vehicle Driver in Metro/Moffusil Bus Transport",
        "organization": "Tamil Nadu State Transport Corporation (TNSTC)", "department": "Transport Operations", "category": "Transport / Driver",
        "vacancies": 850, "salary": "Rs. 17,700 - 56,200 + Bata (Level 2)",
        "qualification": "8th standard pass + Valid HMV Driving Licence with Public Service Vehicle (PSV) Badge",
        "min_age": 24, "max_age": 40, "deadline": "2026-11-12",
        "source_url": "https://www.tnstc.in", "apply_url": "https://www.tnstc.in"
    },
    {
        "id": 54,
        "title": "TNSTC Bus Conductor in Tamil Nadu State Transport Corporation",
        "organization": "Tamil Nadu State Transport Corporation (TNSTC)", "department": "Transport Operations", "category": "Transport / Conductor",
        "vacancies": 650, "salary": "Rs. 17,700 - 56,200 + Daily Allowance (Level 2)",
        "qualification": "SSLC (10th standard) pass with valid Bus Conductor Licence and First Aid Certificate",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-14",
        "source_url": "https://www.tnstc.in", "apply_url": "https://www.tnstc.in"
    },
    {
        "id": 55,
        "title": "TNSTC Assistant Tradesman / Mechanic in Depot Workshops",
        "organization": "Tamil Nadu State Transport Corporation (TNSTC)", "department": "Depot Workshops", "category": "Technical / Automobile",
        "vacancies": 320, "salary": "Rs. 18,200 - 57,900 (Level 2)",
        "qualification": "ITI in Motor Mechanic / Diesel Mechanic / Electrician / Welder / Fitter",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-20",
        "source_url": "https://www.tnstc.in", "apply_url": "https://www.tnstc.in"
    },
    {
        "id": 56,
        "title": "TNSTC Traffic Inspector / Checking Inspector",
        "organization": "Tamil Nadu State Transport Corporation (TNSTC)", "department": "Traffic Vigilance", "category": "Enforcement / Traffic",
        "vacancies": 140, "salary": "Rs. 20,600 - 65,500 (Level 10)",
        "qualification": "Any Bachelor's Degree with experience in transport operations",
        "min_age": 21, "max_age": 40, "deadline": "2026-11-26",
        "source_url": "https://www.tnstc.in", "apply_url": "https://www.tnstc.in"
    },
    {
        "id": 57,
        "title": "TNSTC Depot Clerk and Time Keeper",
        "organization": "Tamil Nadu State Transport Corporation (TNSTC)", "department": "Depot Administration", "category": "Clerical / Administration",
        "vacancies": 180, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "HSC (12th standard) or Degree with computer data entry knowledge",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-22",
        "source_url": "https://www.tnstc.in", "apply_url": "https://www.tnstc.in"
    },
    {
        "id": 58,
        "title": "TWAD Board Assistant Engineer (Civil & Mechanical)",
        "organization": "Tamil Nadu Water Supply and Drainage (TWAD) Board", "department": "Engineering & Water Projects", "category": "Engineering / Civil",
        "vacancies": 115, "salary": "Rs. 37,700 - 1,19,500 (Level 12)",
        "qualification": "B.E / B.Tech in Civil or Mechanical Engineering",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-08",
        "source_url": "https://www.twadboard.tn.gov.in", "apply_url": "https://www.twadboard.tn.gov.in"
    },
    {
        "id": 59,
        "title": "TWAD Board Junior Water Analyst in Regional Testing Laboratories",
        "organization": "TWAD Board", "department": "Water Quality Division", "category": "Laboratory / Water Testing",
        "vacancies": 40, "salary": "Rs. 35,400 - 1,12,400 (Level 11)",
        "qualification": "M.Sc in Chemistry, Microbiology, or Environmental Science",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-02",
        "source_url": "https://www.twadboard.tn.gov.in", "apply_url": "https://www.twadboard.tn.gov.in"
    },
    {
        "id": 60,
        "title": "TWAD Board Electrician and Pump Operator",
        "organization": "TWAD Board", "department": "Maintenance Wing", "category": "Technical / Electrical",
        "vacancies": 150, "salary": "Rs. 18,200 - 57,900 (Level 2)",
        "qualification": "ITI in Electrical / Wireman / Pump Operator",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-25",
        "source_url": "https://www.twadboard.tn.gov.in", "apply_url": "https://www.twadboard.tn.gov.in"
    },
    {
        "id": 61,
        "title": "TNPCB Assistant Environmental Engineer (AEE)",
        "organization": "Tamil Nadu Pollution Control Board (TNPCB)", "department": "Environmental Compliance", "category": "Engineering / Environment",
        "vacancies": 65, "salary": "Rs. 37,700 - 1,19,500 (Level 12)",
        "qualification": "B.E / B.Tech in Civil / Chemical / Environmental Engineering and Master's in Environmental Engg",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-12",
        "source_url": "https://www.tnpcb.gov.in", "apply_url": "https://www.tnpcb.gov.in"
    },
    {
        "id": 62,
        "title": "TNPCB Environmental Scientist",
        "organization": "Tamil Nadu Pollution Control Board (TNPCB)", "department": "Scientific Division", "category": "Scientific / Environment",
        "vacancies": 50, "salary": "Rs. 37,700 - 1,19,500 (Level 12)",
        "qualification": "Master's Degree in Science (Chemistry / Environmental Science / Zoology / Botany)",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-12",
        "source_url": "https://www.tnpcb.gov.in", "apply_url": "https://www.tnpcb.gov.in"
    },
    {
        "id": 63,
        "title": "TNPCB Lab Assistant in Regional Pollution Testing Labs",
        "organization": "TNPCB", "department": "Laboratories", "category": "Laboratory / Technical",
        "vacancies": 55, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "Bachelor's Degree in Science (Chemistry / Biology)",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-28",
        "source_url": "https://www.tnpcb.gov.in", "apply_url": "https://www.tnpcb.gov.in"
    },
    {
        "id": 64,
        "title": "CMDA Assistant Planner in Chennai Metropolitan Development Authority",
        "organization": "Chennai Metropolitan Development Authority (CMDA)", "department": "Urban Master Planning", "category": "Urban Planning / Architecture",
        "vacancies": 35, "salary": "Rs. 56,100 - 1,77,500 (Level 22)",
        "qualification": "Master's Degree in Town Planning or Bachelor's in Architecture (B.Arch) / Civil Engg",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-15",
        "source_url": "https://www.cmdachennai.gov.in", "apply_url": "https://www.cmdachennai.gov.in"
    },
    {
        "id": 65,
        "title": "CMDA Junior Architect",
        "organization": "CMDA", "department": "Architecture Division", "category": "Architecture / Design",
        "vacancies": 20, "salary": "Rs. 37,700 - 1,19,500 (Level 12)",
        "qualification": "Bachelor's Degree in Architecture (B.Arch) and Council of Architecture Registration",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-15",
        "source_url": "https://www.cmdachennai.gov.in", "apply_url": "https://www.cmdachennai.gov.in"
    },
    {
        "id": 66,
        "title": "CMDA Planning Assistant Grade-II",
        "organization": "CMDA", "department": "Development Control", "category": "Technical / Drafting",
        "vacancies": 40, "salary": "Rs. 35,400 - 1,12,400 (Level 11)",
        "qualification": "Diploma in Civil Engineering or Architectural Assistantship",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-30",
        "source_url": "https://www.cmdachennai.gov.in", "apply_url": "https://www.cmdachennai.gov.in"
    },
    {
        "id": 67,
        "title": "TASMAC Shop Supervisor in Government Retail Vending Outlets",
        "organization": "TASMAC Ltd", "department": "Prohibition and Excise", "category": "Retail / Store Management",
        "vacancies": 500, "salary": "Rs. 13,000 - 18,000 Consolidated + Allowances",
        "qualification": "Any Bachelor's Degree from a recognized University",
        "min_age": 21, "max_age": 40, "deadline": "2026-11-10",
        "source_url": "https://www.tasmac.co.in", "apply_url": "https://www.tasmac.co.in"
    },
    {
        "id": 68,
        "title": "TASMAC Shop Salesman in District Distribution Centres",
        "organization": "TASMAC Ltd", "department": "Prohibition and Excise", "category": "Retail / Sales",
        "vacancies": 750, "salary": "Rs. 11,000 - 15,000 Consolidated + EPF",
        "qualification": "HSC (12th standard) pass",
        "min_age": 21, "max_age": 40, "deadline": "2026-11-10",
        "source_url": "https://www.tasmac.co.in", "apply_url": "https://www.tasmac.co.in"
    },
    {
        "id": 69,
        "title": "TNPL Semi-Skilled Trainee in Paper Manufacturing Units (Karur/Mondipatti)",
        "organization": "Tamil Nadu Newsprint and Papers Limited (TNPL)", "department": "Production & Pulp Mills", "category": "Manufacturing / Industrial",
        "vacancies": 95, "salary": "Rs. 18,500 - 45,000 + Subsidized Quarters",
        "qualification": "Diploma in Chemical / Mechanical / Electrical Engineering or ITI First Class",
        "min_age": 18, "max_age": 30, "deadline": "2026-11-20",
        "source_url": "https://www.tnpl.com", "apply_url": "https://www.tnpl.com/careers"
    },
    {
        "id": 70,
        "title": "TNPL Graduate Engineer Trainee (Mechanical, Chemical, Electrical)",
        "organization": "TNPL", "department": "Engineering Divisions", "category": "Engineering / Trainee",
        "vacancies": 40, "salary": "Rs. 35,000 Stipend (1st Year) -> Level 10 Scale",
        "qualification": "B.E / B.Tech in Mechanical, Chemical, Electrical, or Pulp & Paper Technology (60%+)",
        "min_age": 21, "max_age": 30, "deadline": "2026-11-25",
        "source_url": "https://www.tnpl.com", "apply_url": "https://www.tnpl.com/careers"
    },
    {
        "id": 71,
        "title": "TIDCO Investment Promotion Executive",
        "organization": "Tamil Nadu Industrial Development Corporation (TIDCO)", "department": "Industries Department", "category": "Corporate / Investment",
        "vacancies": 15, "salary": "Rs. 50,000 - 75,000 Consolidated",
        "qualification": "MBA (Finance/Marketing) or B.E + MBA with industrial facilitation experience",
        "min_age": 22, "max_age": 35, "deadline": "2026-12-10",
        "source_url": "https://tidco.com", "apply_url": "https://tidco.com/careers"
    },
    {
        "id": 72,
        "title": "SIPCOT Industrial Estate Project Engineer",
        "organization": "State Industries Promotion Corporation of Tamil Nadu (SIPCOT)", "department": "Infrastructure Projects", "category": "Civil Engineering / Project Management",
        "vacancies": 25, "salary": "Rs. 37,700 - 1,19,500 (Level 12)",
        "qualification": "B.E in Civil Engineering with experience in industrial layout infrastructure",
        "min_age": 21, "max_age": 37, "deadline": "2026-12-05",
        "source_url": "https://sipcot.tn.gov.in", "apply_url": "https://sipcot.tn.gov.in"
    },
    {
        "id": 73,
        "title": "ELCOT Network Support Engineer in State Data Centres",
        "organization": "Electronics Corporation of Tamil Nadu (ELCOT)", "department": "Information Technology Department", "category": "IT / Networking",
        "vacancies": 60, "salary": "Rs. 30,000 - 45,000 Consolidated",
        "qualification": "B.E (CSE/IT/ECE) or MCA / B.Sc (Computer Science) with CCNA / Network Certification",
        "min_age": 21, "max_age": 35, "deadline": "2026-11-18",
        "source_url": "https://elcot.in", "apply_url": "https://elcot.in/careers"
    },
    {
        "id": 74,
        "title": "ELCOT Hardware Service Technician in e-Governance District Hubs",
        "organization": "ELCOT", "department": "IT Operations", "category": "IT / Hardware Support",
        "vacancies": 90, "salary": "Rs. 20,000 - 28,000 Consolidated",
        "qualification": "Diploma in Computer / ECE / IT or ITI Hardware & Networking",
        "min_age": 18, "max_age": 35, "deadline": "2026-11-18",
        "source_url": "https://elcot.in", "apply_url": "https://elcot.in/careers"
    },
    {
        "id": 75,
        "title": "High Court of Madras Chobdar and Office Assistant",
        "organization": "High Court of Madras", "department": "Judicial Administration", "category": "Office Administration / Attendant",
        "vacancies": 310, "salary": "Rs. 15,700 - 50,000 (Level 1)",
        "qualification": "Pass in 8th Standard with ability to ride bicycle",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-20",
        "source_url": "https://www.hcmadras.tn.nic.in", "apply_url": "https://www.hcmadras.tn.nic.in"
    },
    {
        "id": 76,
        "title": "High Court of Madras Library Assistant",
        "organization": "High Court of Madras", "department": "Judges Library", "category": "Library / Legal Archival",
        "vacancies": 18, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "Bachelor's Degree in Library & Information Science (B.L.I.S) or Any Degree",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-28",
        "source_url": "https://www.hcmadras.tn.nic.in", "apply_url": "https://www.hcmadras.tn.nic.in"
    },
    {
        "id": 77,
        "title": "High Court of Madras Driver in Principal Seat & Madurai Bench",
        "organization": "High Court of Madras", "department": "Transport Wing", "category": "Transport / Driver",
        "vacancies": 45, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "Pass in 10th Standard (SSLC) with valid Light Motor Vehicle Driving Licence (min 5 yrs exp)",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-25",
        "source_url": "https://www.hcmadras.tn.nic.in", "apply_url": "https://www.hcmadras.tn.nic.in"
    },
    {
        "id": 78,
        "title": "Chennai District Collectorate Junior Assistant (Compassionate / Direct)",
        "organization": "Chennai District Administration", "department": "Revenue and Disaster Management", "category": "Clerical / Revenue",
        "vacancies": 85, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "HSC (12th standard) pass or Any Degree from recognized board",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-15",
        "source_url": "https://chennai.nic.in", "apply_url": "https://chennai.nic.in"
    },
    {
        "id": 79,
        "title": "Coimbatore District Collectorate Village Assistant (Gramathalaiyaari)",
        "organization": "Coimbatore Revenue Administration", "department": "Revenue Department", "category": "Village Revenue Administration",
        "vacancies": 120, "salary": "Rs. 11,100 - 35,100 (Special Pay Scale)",
        "qualification": "Pass in 5th Standard, can read and write Tamil fluently, cycling knowledge",
        "min_age": 21, "max_age": 37, "deadline": "2026-11-10",
        "source_url": "https://coimbatore.nic.in", "apply_url": "https://coimbatore.nic.in"
    },
    {
        "id": 80,
        "title": "Madurai District Collectorate Village Assistant",
        "organization": "Madurai Revenue Administration", "department": "Revenue Department", "category": "Village Revenue Administration",
        "vacancies": 95, "salary": "Rs. 11,100 - 35,100 (Special Pay Scale)",
        "qualification": "Pass in 5th Standard, Tamil literacy, resident of the same taluk",
        "min_age": 21, "max_age": 37, "deadline": "2026-11-10",
        "source_url": "https://madurai.nic.in", "apply_url": "https://madurai.nic.in"
    },
    {
        "id": 81,
        "title": "Tiruchirappalli District Collectorate Record Clerk",
        "organization": "Tiruchirappalli District Administration", "department": "District Revenue Office", "category": "Clerical / Archives",
        "vacancies": 35, "salary": "Rs. 15,900 - 50,400 (Level 2)",
        "qualification": "SSLC (10th standard) pass",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-18",
        "source_url": "https://tiruchirappalli.nic.in", "apply_url": "https://tiruchirappalli.nic.in"
    },
    {
        "id": 82,
        "title": "Salem District Collectorate Revenue Assistant",
        "organization": "Salem Revenue Administration", "department": "Revenue Department", "category": "Clerical / Revenue",
        "vacancies": 50, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "Any Bachelor's Degree with Tamil proficiency",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-20",
        "source_url": "https://salem.nic.in", "apply_url": "https://salem.nic.in"
    },
    {
        "id": 83,
        "title": "Tirunelveli District Collectorate Office Assistant",
        "organization": "Tirunelveli District Administration", "department": "General Administration", "category": "Office Attendant",
        "vacancies": 60, "salary": "Rs. 15,700 - 50,000 (Level 1)",
        "qualification": "Pass in 8th Standard with cycling knowledge",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-15",
        "source_url": "https://tirunelveli.nic.in", "apply_url": "https://tirunelveli.nic.in"
    },
    {
        "id": 84,
        "title": "Social Welfare Department Anganwadi Main Worker in Rural Centres",
        "organization": "Department of Social Welfare & Women Empowerment", "department": "Integrated Child Development Services (ICDS)", "category": "Child Care / Nutrition",
        "vacancies": 1200, "salary": "Rs. 7,700 - 24,200 Special Pay + Monthly Honorarium",
        "qualification": "SSLC (10th standard) pass (Female candidates residing in the same village/ward)",
        "min_age": 25, "max_age": 35, "deadline": "2026-11-05",
        "source_url": "https://www.icds.tn.nic.in", "apply_url": "https://www.icds.tn.nic.in"
    },
    {
        "id": 85,
        "title": "Social Welfare Department Anganwadi Mini Worker",
        "organization": "Department of Social Welfare & Women Empowerment", "department": "ICDS Hamlets", "category": "Child Care / Nutrition",
        "vacancies": 450, "salary": "Rs. 5,000 - 16,000 Special Pay + Allowances",
        "qualification": "SSLC (10th standard) pass (Local resident female)",
        "min_age": 25, "max_age": 35, "deadline": "2026-11-05",
        "source_url": "https://www.icds.tn.nic.in", "apply_url": "https://www.icds.tn.nic.in"
    },
    {
        "id": 86,
        "title": "Social Welfare Department Anganwadi Helper (Sathunavu Amaippalar)",
        "organization": "Department of Social Welfare", "department": "Nutritious Meal Programme", "category": "Child Nutrition / Meal Organizer",
        "vacancies": 950, "salary": "Rs. 4,100 - 12,500 Special Pay + Rations",
        "qualification": "Pass in 8th Standard (ability to read and write Tamil)",
        "min_age": 20, "max_age": 40, "deadline": "2026-11-05",
        "source_url": "https://www.icds.tn.nic.in", "apply_url": "https://www.icds.tn.nic.in"
    },
    {
        "id": 87,
        "title": "Midday Meal Scheme Cook / Chef (Sathunavu Samaiyalar)",
        "organization": "Social Welfare & Nutritious Meal Programme Department", "department": "School Meal Centres", "category": "Nutrition / Cooking",
        "vacancies": 800, "salary": "Rs. 3,500 - 10,000 Consolidated + Allowance",
        "qualification": "Ability to read and write Tamil, local resident within 3 km of school",
        "min_age": 21, "max_age": 40, "deadline": "2026-11-12",
        "source_url": "https://www.tn.gov.in", "apply_url": "https://www.tn.gov.in"
    },
    {
        "id": 88,
        "title": "Primary Health Centre Village Health Nurse (VHN)",
        "organization": "Directorate of Public Health and Preventive Medicine", "department": "Rural Health Wing", "category": "Healthcare / Nursing",
        "vacancies": 350, "salary": "Rs. 20,600 - 65,500 (Level 10)",
        "qualification": "HSC (12th) + ANM Diploma from recognized Nursing Council",
        "min_age": 18, "max_age": 42, "deadline": "2026-11-18",
        "source_url": "https://www.dphpm.tn.gov.in", "apply_url": "https://www.dphpm.tn.gov.in"
    },
    {
        "id": 89,
        "title": "Municipal Corporation Sanitary Inspector in Urban Local Bodies",
        "organization": "Directorate of Municipal Administration", "department": "Urban Sanitation & Health", "category": "Public Health / Sanitation",
        "vacancies": 160, "salary": "Rs. 35,400 - 1,12,400 (Level 11)",
        "qualification": "B.Sc (Chemistry) + Sanitary Inspector Diploma from Gandhigram or recognized Institute",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-30",
        "source_url": "https://www.tn.gov.in/cma", "apply_url": "https://www.tn.gov.in/cma"
    },
    {
        "id": 90,
        "title": "Municipal Corporation Tax Collector Grade-II",
        "organization": "Directorate of Municipal Administration", "department": "Revenue Wing", "category": "Revenue / Tax Collection",
        "vacancies": 110, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "SSLC (10th standard) pass or HSC (12th)",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-26",
        "source_url": "https://www.tn.gov.in/cma", "apply_url": "https://www.tn.gov.in/cma"
    },
    {
        "id": 91,
        "title": "Municipal Corporation Pipe Line Fitter & Water Inspector",
        "organization": "Municipal Administration and Water Supply Department", "department": "Drinking Water Supply", "category": "Technical / Plumbing",
        "vacancies": 180, "salary": "Rs. 18,200 - 57,900 (Level 2)",
        "qualification": "ITI in Fitter / Plumbing with experience in municipal pipelines",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-22",
        "source_url": "https://www.tn.gov.in/cma", "apply_url": "https://www.tn.gov.in/cma"
    },
    {
        "id": 92,
        "title": "Directorate of Sericulture Sericulture Demonstrator",
        "organization": "Directorate of Sericulture, Salem", "department": "Handlooms & Textiles", "category": "Agriculture / Sericulture",
        "vacancies": 70, "salary": "Rs. 18,200 - 57,900 (Level 2)",
        "qualification": "SSLC (10th standard) pass with Sericulture Training Certificate",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-25",
        "source_url": "https://sericulture.tn.gov.in", "apply_url": "https://sericulture.tn.gov.in"
    },
    {
        "id": 93,
        "title": "Department of Fisheries Marine Mechanic in Fishing Harbours",
        "organization": "Department of Fisheries and Fishermen Welfare", "department": "Marine Engineering", "category": "Technical / Marine",
        "vacancies": 45, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "ITI in Diesel Mechanic / Marine Mechanic or Diploma in Mechanical Engineering",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-28",
        "source_url": "https://fisheries.tn.gov.in", "apply_url": "https://fisheries.tn.gov.in"
    },
    {
        "id": 94,
        "title": "Department of Horticulture Garden Supervisor in Government Botanical Gardens",
        "organization": "Department of Horticulture and Plantation Crops", "department": "Botanical Gardens", "category": "Horticulture / Agriculture",
        "vacancies": 65, "salary": "Rs. 20,600 - 65,500 (Level 10)",
        "qualification": "Diploma in Horticulture or B.Sc in Horticulture / Botany",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-04",
        "source_url": "https://tnhorticulture.tn.gov.in", "apply_url": "https://tnhorticulture.tn.gov.in"
    },
    {
        "id": 95,
        "title": "Animal Husbandry Department Livestock Inspector Grade-II",
        "organization": "Department of Animal Husbandry and Veterinary Services", "department": "Veterinary Dispensaries", "category": "Animal Husbandry / Livestock",
        "vacancies": 280, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "HSC (12th with Vocational Biology) + Livestock Inspector Training Course",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-19",
        "source_url": "https://ahim.tn.gov.in", "apply_url": "https://ahim.tn.gov.in"
    },
    {
        "id": 96,
        "title": "Agriculture Department Seed Certification Assistant",
        "organization": "Department of Seed Certification and Organic Certification", "department": "Quality Assurance", "category": "Agriculture / Quality Control",
        "vacancies": 55, "salary": "Rs. 20,600 - 65,500 (Level 10)",
        "qualification": "Diploma in Agriculture or B.Sc in Agriculture",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-27",
        "source_url": "https://seedtamilnadu.tn.gov.in", "apply_url": "https://seedtamilnadu.tn.gov.in"
    },
    {
        "id": 97,
        "title": "Highways Department Road Inspector Grade-II",
        "organization": "Highways Department, Tamil Nadu", "department": "Construction & Maintenance", "category": "Technical / Road Maintenance",
        "vacancies": 220, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "ITI in Civil Draughtsman or Diploma in Civil Engineering",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-23",
        "source_url": "https://www.tnhighways.gov.in", "apply_url": "https://www.tnhighways.gov.in"
    },
    {
        "id": 98,
        "title": "PWD Electrician and AC Technician in Government Buildings",
        "organization": "Public Works Department (PWD)", "department": "Electrical Wing", "category": "Technical / Electrical",
        "vacancies": 140, "salary": "Rs. 18,200 - 57,900 (Level 2)",
        "qualification": "ITI in Electrician / Wireman / AC & Refrigeration with 'B' Licence",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-29",
        "source_url": "https://www.tn.gov.in/pwd", "apply_url": "https://www.tn.gov.in/pwd"
    },
    {
        "id": 99,
        "title": "Civil Supplies Corporation (TNCSC) Bill Clerk in Direct Purchase Centres",
        "organization": "Tamil Nadu Civil Supplies Corporation (TNCSC)", "department": "Paddy Procurement", "category": "Clerical / Procurement",
        "vacancies": 650, "salary": "Rs. 12,000 - 18,000 Seasonal Pay + Dearness Allowance",
        "qualification": "HSC (12th standard) pass or Any Degree with basic mathematics",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-15",
        "source_url": "https://www.tncsc.tn.gov.in", "apply_url": "https://www.tncsc.tn.gov.in"
    },
    {
        "id": 100,
        "title": "Civil Supplies Corporation Godown Keeper / Assistant Quality Inspector",
        "organization": "TNCSC", "department": "Storage & Warehousing", "category": "Quality Inspection / Warehouse",
        "vacancies": 210, "salary": "Rs. 20,600 - 65,500 (Level 10)",
        "qualification": "B.Sc in Chemistry, Botany, Zoology, or B.Sc Agriculture",
        "min_age": 18, "max_age": 37, "deadline": "2026-11-21",
        "source_url": "https://www.tncsc.tn.gov.in", "apply_url": "https://www.tncsc.tn.gov.in"
    },
    {
        "id": 101,
        "title": "Forest Department Anti-Poaching Watcher in Wildlife Sanctuaries",
        "organization": "Tamil Nadu Forest Department", "department": "Wildlife Sanctuaries & Tiger Reserves", "category": "Forestry / Wildlife Protection",
        "vacancies": 300, "salary": "Rs. 14,000 Consolidated + Forest Risk Allowance",
        "qualification": "Ability to read and write Tamil, robust physical fitness (local tribal youth given priority)",
        "min_age": 18, "max_age": 35, "deadline": "2026-11-12",
        "source_url": "https://www.forests.tn.gov.in", "apply_url": "https://www.forests.tn.gov.in"
    },
    {
        "id": 102,
        "title": "Hindu Religious & Charitable Endowments (HR&CE) Temple Executive Officer Grade-IV",
        "organization": "HR & CE Department, Tamil Nadu", "department": "Temple Administration", "category": "Religious Administration / Accounts",
        "vacancies": 125, "salary": "Rs. 19,500 - 62,000 (Level 3)",
        "qualification": "SSLC (10th standard) pass or equivalent; must profess Hindu religion",
        "min_age": 18, "max_age": 37, "deadline": "2026-12-05",
        "source_url": "https://hrce.tn.gov.in", "apply_url": "https://hrce.tn.gov.in"
    }
]

print(f"Generated {len(NEW_EXAMS)} extra exams and {len(NEW_JOBS)} extra jobs.")
