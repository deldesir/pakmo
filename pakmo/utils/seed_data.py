from pakmo.models import (MessageTemplate, School, Permission, Role, RolePermission,
                        Person, User, UserRole, AcademicPeriod, EducationLevel, Subject,
                        Course as NewCourse, SchoolMembership, CourseEnrollment,
                        GradeScale, GradeScaleLevel, EvaluationType, CourseEvaluation, StudentGrade) # Added Grading Models
from pakmo import db
from flask import current_app
from werkzeug.security import generate_password_hash
import random
from datetime import date, timedelta # timedelta for due_date calculation

# --- Default Templates (unchanged) ---
DEFAULT_TEMPLATES = [
    {
        "name": "action_needed_activity_gap_gt_14",
        "text": "Hi {{first_name}},\n\nI noticed it's been a little while ({{relevant_enrollment.activity_gap}} days) since your last activity in the course \"{{relevant_enrollment.course_name}}\".\n\nJust checking in to see if everything is alright or if there's anything I can help you with to get back on track. Your progress is currently at {{relevant_enrollment.progress_percentage}}%.\n\nWe're here to support you!",
        "description": "Default template for students with an activity gap greater than 14 days."
    },
    {
        "name": "action_needed_activity_gap_gt_7",
        "text": "Hi {{first_name}},\n\nI'm checking in on your course \"{{relevant_enrollment.course_name}}\". I see your last activity was {{relevant_enrollment.activity_gap}} days ago.\n\nIs there anything I can assist you with, or any questions you have? Your current progress is {{relevant_enrollment.progress_percentage}}%.\n\nLooking forward to seeing you back!",
        "description": "Default template for students with an activity gap greater than 7 days (but not more than 14)."
    },
    {
        "name": "action_needed_progress_lt_20_percent",
        "text": "Hi {{first_name}},\n\nI'm looking at your progress in \"{{relevant_enrollment.course_name}}\" and see you're currently at {{relevant_enrollment.progress_percentage}}%.\n\nIf you're facing any challenges getting started or moving through the initial content, please let me know. I'm happy to help in any way I can.",
        "description": "Default template for students with progress less than 20% (and not in 'Not Started' status)."
    },
    {
        "name": "action_needed_status_not_started",
        "text": "Hi {{first_name}},\n\nWelcome to the course \"{{relevant_enrollment.course_name}}\"! I see you're enrolled and ready to go.\n\nJust wanted to reach out and see if you have any questions before you begin or if there's anything specific you're looking forward to. Don't hesitate to ask if you need any setup assistance.\n\nBest of luck with the course!",
        "description": "Default template for students whose status in a course is \"Not Started\"."
    },
    {
        "name": "action_needed_status_inactive",
        "text": "Hi {{first_name}},\n\nI'm reviewing enrollments for \"{{relevant_enrollment.course_name}}\" and noticed your status is currently 'Inactive'. This usually means there's been an extended period without activity or progress.\n\nIf you're planning to continue, or if there's something preventing you, please let me know. We can discuss options to help you re-engage. Your last recorded progress was {{relevant_enrollment.progress_percentage}}%.\n",
        "description": "Default template for students whose status is \"Inactive\"."
    },
    {
        "name": "action_needed_general_checkin",
        "text": "Hi {{first_name}},\n\nThis is a friendly check-in regarding your course: \"{{relevant_enrollment.course_name}}\".\nYour current progress: {{relevant_enrollment.progress_percentage}}%\nLast activity: {{relevant_enrollment.last_activity_date}}\nStatus: {{relevant_enrollment.status}}\n\nHow are things going? Please let me know if you need any assistance, have questions, or want to discuss your progress. You can reach me by replying here or contacting {{email}} if you prefer.\n\nBest regards.",
        "description": "A general-purpose check-in template for the Action Needed dashboard."
    }
]

def seed_message_templates():
    print("Starting to seed message templates...")
    # ... (implementation unchanged) ...
    for template_data in DEFAULT_TEMPLATES:
        existing_template = MessageTemplate.query.filter_by(name=template_data["name"]).first()
        if not existing_template:
            try:
                new_template = MessageTemplate(name=template_data["name"], template_text=template_data["text"], description=template_data["description"])
                db.session.add(new_template)
                db.session.commit()
            except Exception as e: db.session.rollback(); print(f"Err TPL {template_data['name']}: {e}")
    print("Message templates seeding complete.")


# --- School and System Config (unchanged) ---
SCHOOLS_TO_SEED = [
    {"name": "Académie Soleil Levant", "motto": "Illuminating Minds", "email_domain": "soleillevant.edu.ht"},
    {"name": "École Vision Claire", "motto": "Clarity in Education", "email_domain": "visionclaire.edu.ht"},
]
DEFAULT_ADMIN_USERNAME = "sysadmin"
DEFAULT_ADMIN_EMAIL = "sysadmin@pakmo.app"
DEFAULT_ADMIN_PASSWORD = "password"

def seed_schools():
    print("Starting to seed schools...")
    # ... (implementation unchanged) ...
    seeded_schools_map = {}
    for school_data in SCHOOLS_TO_SEED:
        school = School.query.filter_by(name=school_data["name"]).first()
        if not school: school = School(name=school_data["name"], motto=school_data.get("motto"), email=f"info@{school_data['email_domain']}") ; db.session.add(school)
        seeded_schools_map[school.name] = school
    try: db.session.commit(); [db.session.refresh(s) for s in seeded_schools_map.values() if s.id is None]; print("Schools committed.")
    except Exception as e: db.session.rollback(); print(f"Err Schools: {e}"); return {}
    return {name: School.query.get(obj.id) for name, obj in seeded_schools_map.items()}


def seed_permissions_and_system_roles():
    print("Starting to seed permissions and system roles...")
    # ... (implementation largely unchanged, ensures SystemAdmin role and permissions) ...
    # ... returns sys_admin_role ...
    created_permissions = {}
    permissions_to_seed = [
        {'name': 'system:admin', 'description': 'Overall system administration capabilities.'},
        {'name': 'school:admin', 'description': 'Administer a specific school.'},
        {'name': 'user:manage', 'description': 'Ability to create, edit, and delete users.'},
        {'name': 'role:manage', 'description': 'Ability to manage roles and permissions.'},
        {'name': 'course:manage', 'description': 'Ability to manage courses.'},
        {'name': 'enrollment:manage', 'description': 'Ability to manage student enrollments.'},
        {'name': 'grading:manage', 'description': 'Ability to manage grading scales, types, and grades.'},
    ]
    for perm_data in permissions_to_seed:
        perm = Permission.query.filter_by(name=perm_data['name']).first()
        if not perm: perm = Permission(name=perm_data['name'], description=perm_data['description']); db.session.add(perm)
        created_permissions[perm.name] = perm
    db.session.flush()
    sys_admin_role = Role.query.filter_by(name="SystemAdmin", school_id=None).first()
    if not sys_admin_role: sys_admin_role = Role(name="SystemAdmin", description="System Administrator", school_id=None); db.session.add(sys_admin_role)
    db.session.flush()
    if sys_admin_role and sys_admin_role.id:
        for perm_obj in created_permissions.values():
            if perm_obj.id and not RolePermission.query.filter_by(role_id=sys_admin_role.id, permission_id=perm_obj.id).first():
                db.session.add(RolePermission(role_id=sys_admin_role.id, permission_id=perm_obj.id))
    try: db.session.commit(); print("Permissions and system roles committed.")
    except Exception as e: db.session.rollback(); print(f"Err Perm/Roles: {e}")
    return sys_admin_role

# --- Persons, Users, Memberships (largely unchanged) ---
PERSON_SAMPLES = {
    'admin': [{"first_name": "Alice", "last_name": "AdminP"}],
    'teacher': [{"first_name": "Robert", "last_name": "Prof"}, {"first_name": "Sophie", "last_name": "Teach"}],
    'student': [{"first_name": "Charlie", "last_name": "Stu"}, {"first_name": "Eve", "last_name": "Learns"}],
}
def seed_persons_and_memberships(schools_map):
    print("Starting to seed persons, users, memberships...")
    # ... (implementation mostly unchanged, returns persons_by_school_and_role) ...
    if not schools_map: print("No schools. Aborting PUM."); return {}
    persons_map = {sid: {role: [] for role in PERSON_SAMPLES} for sid in [s.id for s in schools_map.values()]}
    for s_name, s_obj in schools_map.items():
        domain = s_obj.email.split('@')[-1]
        for role, samples in PERSON_SAMPLES.items():
            for i, p_sample in enumerate(samples):
                email = f"{p_sample['first_name'].lower()}.{p_sample['last_name'].lower()}{i}@{domain}"
                uname = f"{p_sample['first_name'][0].lower()}{p_sample['last_name'].lower()}{i}.{s_obj.id}"
                person = Person.query.filter_by(email=email).first()
                if not person: person = Person(first_name=p_sample['first_name'], last_name=p_sample['last_name'], email=email); db.session.add(person)
                try: db.session.flush()
                except: db.session.rollback(); continue
                persons_map[s_obj.id][role].append(person)
                user = User.query.filter_by(username=uname).first()
                if not user: user = User(person_id=person.id, username=uname, password_hash=generate_password_hash(DEFAULT_ADMIN_PASSWORD)); db.session.add(user)
                if not SchoolMembership.query.filter_by(person_id=person.id, school_id=s_obj.id, role=role).first():
                    db.session.add(SchoolMembership(person_id=person.id, school_id=s_obj.id, role=role, status='active', start_date=date.today()))
    try: db.session.commit(); print("Persons, users, memberships committed.")
    except Exception as e: db.session.rollback(); print(f"Err PUM: {e}"); return {}
    return persons_map


# --- Academic Structures (unchanged) ---
ACADEMIC_STRUCTURE_SAMPLES = {
    "academic_periods": [{"name": "2024-2025 Année Scolaire", "start_date": date(2024,9,2), "end_date": date(2025,6,27)}, {"name": "2024-2025 T1", "parent_offset":0, "start_date":date(2024,9,2), "end_date":date(2024,12,20)}],
    "education_levels": [{"name": "Fondamental Cycle", "type":"Cycle"}, {"name": "AF1", "type":"Niveau", "parent_name":"Fondamental Cycle", "is_enrollable":1}],
    "subjects": [{"name": "Mathématiques", "code": "MATH"}, {"name": "Français", "code": "FRAN"}]
}
def seed_academic_structures_for_schools(schools_map):
    print("Starting to seed academic structures...")
    # ... (implementation unchanged, returns all_s_structs) ...
    if not schools_map: print("No schools. Aborting AS."); return {}
    all_s_structs = {s_obj.id: {"academic_periods": [], "education_levels": {}, "subjects": {}} for s_obj in schools_map.values()}
    for s_obj in schools_map.values():
        s_id = s_obj.id
        created_aps = []
        for i, ap_data in enumerate(ACADEMIC_STRUCTURE_SAMPLES["academic_periods"]):
            p_id=created_aps[i-ap_data["parent_offset"]-1].id if ap_data.get("parent_offset") is not None and 0<=i-ap_data["parent_offset"]-1<len(created_aps) else None
            ap=AcademicPeriod.query.filter_by(name=ap_data["name"],school_id=s_id).first()
            if not ap: ap=AcademicPeriod(name=ap_data["name"],school_id=s_id,start_date=ap_data["start_date"],end_date=ap_data["end_date"],parent_id=p_id); db.session.add(ap)
            created_aps.append(ap)
        all_s_structs[s_id]["academic_periods"]=created_aps; db.session.flush()
        for el_data in ACADEMIC_STRUCTURE_SAMPLES["education_levels"]:
            p_lvl=all_s_structs[s_id]["education_levels"].get(el_data.get("parent_name")); p_lvl_id=p_lvl.id if p_lvl else None
            el=EducationLevel.query.filter_by(name=el_data["name"],school_id=s_id).first()
            if not el: el=EducationLevel(name=el_data["name"],school_id=s_id,level_type_name=el_data["type"],parent_id=p_lvl_id,is_enrollable=el_data.get("is_enrollable",0)); db.session.add(el)
            all_s_structs[s_id]["education_levels"][el.name]=el; db.session.flush()
        for subj_data in ACADEMIC_STRUCTURE_SAMPLES["subjects"]:
            subj=Subject.query.filter_by(name=subj_data["name"],school_id=s_id).first()
            if not subj: subj=Subject(name=subj_data["name"],school_id=s_id,code=subj_data["code"]); db.session.add(subj)
            all_s_structs[s_id]["subjects"][subj.name]=subj
    try: db.session.commit(); print("Academic structures committed.")
    except Exception as e: db.session.rollback(); print(f"Err AS: {e}"); return {}
    return all_s_structs

# --- Grading Samples ---
GRADING_SAMPLES = {
    "grade_scales": [
        {"name": "Standard A-F", "scale_type": "letter", "is_system": True, "levels": [
            {"label": "A", "numeric_value": 4.0, "min_score_inclusive": 90}, {"label": "B", "numeric_value": 3.0, "min_score_inclusive": 80},
            {"label": "F", "numeric_value": 0.0, "max_score_exclusive": 60, "is_passing_grade": False}]},
        {"name": "Pass/Fail", "scale_type": "pass_fail", "is_system": True, "levels": [{"label": "Pass"}, {"label": "Fail", "is_passing_grade": False}]}],
    "evaluation_types": [
        {"name": "Examen Final", "is_system": True}, {"name": "Devoir", "is_system": True},
        {"name": "Participation Scolaire", "is_system": False, "school_specific": True}] # Example school-specific
}

def seed_grade_scales_and_levels(schools_map):
    print("Starting to seed grade scales & levels...")
    # ... (implementation as before, returns created_scales_map) ...
    created_scales_map = {}
    for scale_data in GRADING_SAMPLES["grade_scales"]:
        s_id = list(schools_map.values())[0].id if not scale_data.get("is_system") and schools_map else None
        gs = GradeScale.query.filter_by(name=scale_data["name"], school_id=s_id).first()
        if not gs:
            gs = GradeScale(name=scale_data["name"], scale_type=scale_data["scale_type"], description=scale_data.get("description"), school_id=s_id)
            db.session.add(gs); db.session.flush()
            for level_data in scale_data["levels"]:
                db.session.add(GradeScaleLevel(grade_scale_id=gs.id, label=level_data["label"], numeric_value=level_data.get("numeric_value"),
                                                min_score_inclusive=level_data.get("min_score_inclusive"), max_score_exclusive=level_data.get("max_score_exclusive"),
                                                is_passing_grade=level_data.get("is_passing_grade", True)))
        created_scales_map[(s_id, gs.name)] = gs
    try: db.session.commit(); print("Grade scales & levels committed.")
    except Exception as e: db.session.rollback(); print(f"Err GSL: {e}")
    return created_scales_map

def seed_evaluation_types(schools_map):
    print("Starting to seed evaluation types...")
    # ... (implementation as before, returns created_eval_types_map) ...
    created_eval_types_map = {}
    for et_data in GRADING_SAMPLES["evaluation_types"]:
        s_id = list(schools_map.values())[0].id if et_data.get("school_specific") and schools_map else None
        et = EvaluationType.query.filter_by(name=et_data["name"], school_id=s_id).first()
        if not et: et = EvaluationType(name=et_data["name"], description=et_data.get("description"), default_weight=et_data.get("default_weight"), school_id=s_id); db.session.add(et)
        created_eval_types_map[(s_id, et.name)] = et
    try: db.session.commit(); print("Evaluation types committed.")
    except Exception as e: db.session.rollback(); print(f"Err ET: {e}")
    return created_eval_types_map

# --- Courses, Evaluations, Enrollments, StudentGrades ---
COURSE_SAMPLES_PER_LEVEL_SUBJECT = {"AF1": {"Mathématiques": "Intro", "Français": "Comm"}}
def seed_courses_evals_enroll_grades(schools_map, all_s_structs, persons_map, created_scales, created_eval_types):
    print("Starting to seed courses, evaluations, enrollments, and grades...")
    if not all([all_s_structs, persons_map, created_scales, created_eval_types]): print("Missing data. Abort."); return

    course_c, eval_c, enroll_c, grade_c = 0,0,0,0

    # Get a system "Standard A-F" scale and "Examen Final" type for reuse
    default_gs = next((s for k,s in created_scales.items() if k[1] == "Standard A-F"), list(created_scales.values())[0] if created_scales else None)
    default_et = next((t for k,t in created_eval_types.items() if k[1] == "Examen Final"), list(created_eval_types.values())[0] if created_eval_types else None)

    for s_id, structs in all_s_structs.items():
        s_obj = School.query.get(s_id); print(f"\nProcessing {s_obj.name} for C/E/E/G")
        s_teachers = persons_map.get(s_id,{}).get('teacher',[]); s_students = persons_map.get(s_id,{}).get('student',[])
        ap = next((p for p in structs["academic_periods"] if "Année" in p.name), structs["academic_periods"][0] if structs["academic_periods"] else None)
        if not ap: continue

        for lvl_p, subj_map in COURSE_SAMPLES_PER_LEVEL_SUBJECT.items():
            lvl_o = next((l for n,l in structs["education_levels"].items() if lvl_p in n),None)
            if not lvl_o: continue
            for subj_p, name_sfx in subj_map.items():
                subj_o = next((s for n,s in structs["subjects"].items() if subj_p in n),None)
                if not subj_o: continue
                c_name = f"{subj_o.name} {name_sfx} ({ap.name.split(' ')[0]})"
                course = NewCourse.query.filter_by(name=c_name, school_id=s_id).first()
                if not course:
                    tchr = random.choice(s_teachers) if s_teachers else None
                    course = NewCourse(name=c_name, school_id=s_id, academic_period_id=ap.id, subject_id=subj_o.id, education_level_id=lvl_o.id, teacher_person_id=tchr.id if tchr else None)
                    db.session.add(course); course_c+=1; print(f"  Added Course: {c_name}")
                    db.session.flush() # Get course.id

                    # Add an evaluation
                    if default_et and course.id:
                        eval_name = f"Examen Final - {c_name}"
                        ce = CourseEvaluation.query.filter_by(name=eval_name, course_id=course.id).first()
                        if not ce:
                            ce = CourseEvaluation(course_id=course.id, evaluation_type_id=default_et.id, name=eval_name, max_score=100, weight_in_course=0.5, grade_scale_id=default_gs.id if default_gs else None, due_date=ap.end_date - timedelta(days=15))
                            db.session.add(ce); eval_c+=1; print(f"    Added Eval: {eval_name}")
                            db.session.flush() # Get ce.id

                            # Enroll students and add grades
                            for std in random.sample(s_students, min(len(s_students), 2)): # Enroll some students
                                enroll = CourseEnrollment.query.filter_by(student_person_id=std.id, course_id=course.id).first()
                                if not enroll: enroll = CourseEnrollment(student_person_id=std.id, course_id=course.id, school_id=s_id, status='enrolled'); db.session.add(enroll); enroll_c+=1
                                db.session.flush() # Get enroll.id

                                if default_gs and enroll.id and ce.id: # Add a random grade
                                    sg = StudentGrade.query.filter_by(course_enrollment_id=enroll.id, course_evaluation_id=ce.id).first()
                                    if not sg:
                                        lvl = random.choice(default_gs.grade_scale_levels.all()) if default_gs.grade_scale_levels.count() > 0 else None
                                        score = lvl.min_score_inclusive + random.uniform(0,2) if lvl and lvl.min_score_inclusive is not None else random.randint(50,95)
                                        sg = StudentGrade(course_enrollment_id=enroll.id, course_evaluation_id=ce.id, grade_scale_level_id=lvl.id if lvl else None, numeric_score=score, graded_by_person_id=tchr.id if tchr else None)
                                        db.session.add(sg); grade_c+=1
    try: db.session.commit(); print(f"\nCourses/Evals/Enroll/Grades: {course_c}C, {eval_c}E, {enroll_c}En, {grade_c}G added.")
    except Exception as e: db.session.rollback(); print(f"Err CEEG: {e}")


# --- Admin User & CLI Commands (largely unchanged, but `seed-all` needs to be updated) ---
def create_admin_user_if_not_exists(username=DEFAULT_ADMIN_USERNAME, password=DEFAULT_ADMIN_PASSWORD, email=DEFAULT_ADMIN_EMAIL, first_name="Sys", last_name="Admin"):
    # ... (implementation unchanged) ...
    print(f"Checking for SYSTEM admin user: {username}...")
    admin_user = User.query.filter_by(username=username).first()
    if admin_user: print(f"SYSTEM Admin user '{username}' exists."); return admin_user, Person.query.get(admin_user.person_id)
    sys_admin_role = Role.query.filter_by(name="SystemAdmin", school_id=None).first()
    if not sys_admin_role: print("SysAdmin role not found. Seed permissions/roles first."); sys_admin_role = seed_permissions_and_system_roles()
    if not sys_admin_role: print("Failed to create SysAdmin role. Cannot create SysAdmin."); return None, None
    try:
        admin_person = Person.query.filter_by(email=email).first()
        if not admin_person: admin_person = Person(first_name=first_name, last_name=last_name, email=email); db.session.add(admin_person); db.session.flush()
        admin_user = User(username=username, password_hash=generate_password_hash(password), person_id=admin_person.id, is_active_user=1); db.session.add(admin_user); db.session.flush()
        if not UserRole.query.filter_by(user_id=admin_user.id, role_id=sys_admin_role.id).first(): db.session.add(UserRole(user_id=admin_user.id, role_id=sys_admin_role.id))
        db.session.commit(); print(f"SYSTEM Admin user {username} created."); return admin_user, admin_person
    except Exception as e: db.session.rollback(); print(f"Error creating SYSTEM admin: {e}"); return None, None

def register_cli_commands(app):
    @app.cli.command('seed-all')
    def seed_all_command():
        """Seeds all initial data comprehensively."""
        with app.app_context():
            print("--- STARTING COMPREHENSIVE SEEDING ---")
            seed_message_templates()
            seed_permissions_and_system_roles()

            s_map = seed_schools()
            if not s_map: print("CRITICAL: School seeding failed. Aborting."); return

            p_map = seed_persons_and_memberships(s_map)
            as_map = seed_academic_structures_for_schools(s_map)

            # Seeding grading infrastructure
            gs_map = seed_grade_scales_and_levels(s_map) # Pass s_map for school-specific examples
            et_map = seed_evaluation_types(s_map)     # Pass s_map for school-specific examples

            # Pass all necessary maps to the consolidated course/eval/enroll/grade seeder
            seed_courses_evals_enroll_grades(s_map, as_map, p_map, gs_map, et_map)

            create_admin_user_if_not_exists()
            print("\n--- ALL SEEDING TASKS COMPLETE ---")

    @app.cli.command('seed-templates')
    def seed_templates_command():
        with app.app_context(): seed_message_templates()

    @app.cli.command('seed-core') # Now seeds permissions and system roles
    def seed_core_command():
        with app.app_context(): seed_permissions_and_system_roles()

    @app.cli.command('create-default-admin')
    def create_default_admin_command():
        with app.app_context(): create_admin_user_if_not_exists()

    @app.cli.command('seed-grading-infra') # New specific seeder
    def seed_grading_infra_command():
        with app.app_context():
            s_map = seed_schools() # Need schools if some scales/types are school-specific
            seed_grade_scales_and_levels(s_map)
            seed_evaluation_types(s_map)
            print("Grading infrastructure (scales, types) seeding complete.")
