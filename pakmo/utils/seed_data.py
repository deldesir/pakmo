from pakmo.models import (MessageTemplate, School, Permission, Role, RolePermission,
                        Person, User, UserRole, AcademicPeriod, EducationLevel, Subject,
                        Course as NewCourse, SchoolMembership, CourseEnrollment) # Added SchoolMembership and CourseEnrollment
from pakmo import db
from flask import current_app
from werkzeug.security import generate_password_hash
import random # For course/enrollment seeding

DEFAULT_TEMPLATES = [
    {
        "name": "action_needed_activity_gap_gt_14",
        "text": "Hi {{first_name}},\n\nI noticed it's been a little while ({{relevant_enrollment.activity_gap}} days) since your last activity in the course \"{{relevant_enrollment.course_name}}\".\n\nJust checking in to see if everything is alright or if there's anything I can help you with to get back on track. Your progress is currently at {{relevant_enrollment.progress_percentage}}%.\n\nWe're here to support you!",
        "description": "Default template for students with an activity gap greater than 14 days."
    },
    # ... (other templates remain the same) ...
    {
        "name": "action_needed_general_checkin",
        "text": "Hi {{first_name}},\n\nThis is a friendly check-in regarding your course: \"{{relevant_enrollment.course_name}}\".\nYour current progress: {{relevant_enrollment.progress_percentage}}%\nLast activity: {{relevant_enrollment.last_activity_date}}\nStatus: {{relevant_enrollment.status}}\n\nHow are things going? Please let me know if you need any assistance, have questions, or want to discuss your progress. You can reach me by replying here or contacting {{email}} if you prefer.\n\nBest regards.",
        "description": "A general-purpose check-in template for the Action Needed dashboard. This template will be used by default for the 'General Check-in' reason if not overridden by a site setting."
    }
]

def seed_message_templates():
    """
    Seeds the database with default message templates if they don't already exist.
    """
    print("Starting to seed message templates...")
    count_added = 0
    count_existed = 0

    for template_data in DEFAULT_TEMPLATES:
        existing_template = MessageTemplate.query.filter_by(name=template_data["name"]).first()
        if not existing_template:
            try:
                new_template = MessageTemplate(
                    name=template_data["name"],
                    template_text=template_data["text"],
                    description=template_data["description"]
                )
                db.session.add(new_template)
                db.session.commit() # Commit each template individually to isolate errors
                print(f"Added template: {template_data['name']}")
                count_added += 1
            except Exception as e:
                db.session.rollback()
                print(f"Error adding template {template_data['name']}: {e}")
                current_app.logger.error(f"Error adding template {template_data['name']}: {e}")
        else:
            print(f"Template already exists: {template_data['name']}")
            count_existed += 1

    print(f"Seeding message templates complete. Added: {count_added}, Already Existed: {count_existed}")
    return count_added, count_existed

from datetime import date # Make sure date is imported

# Define multiple schools to seed
SCHOOLS_TO_SEED = [
    {"name": "Académie Soleil Levant", "motto": "Illuminating Minds, Building Futures", "email_domain": "soleillevant.edu.ht"},
    {"name": "École Vision Claire", "motto": "Clarity in Education, Strength in Knowledge", "email_domain": "visionclaire.edu.ht"},
    {"name": "Institut Idéaliste", "motto": "Striving for the Ideal", "email_domain": "idealiste.edu.ht"}
]

DEFAULT_ADMIN_USERNAME = "sysadmin"
DEFAULT_ADMIN_EMAIL = "sysadmin@pakmo.app"
DEFAULT_ADMIN_PASSWORD = "password" # Change in production!

def seed_schools():
    """Seeds multiple schools based on SCHOOLS_TO_SEED list."""
    print("Starting to seed schools...")
    seeded_schools_map = {}
    for school_data in SCHOOLS_TO_SEED:
        school = School.query.filter_by(name=school_data["name"]).first()
        if not school:
            school = School(
                name=school_data["name"],
                motto=school_data.get("motto"),
                email=f"info@{school_data['email_domain']}",
            )
            db.session.add(school)
            print(f"Added school: {school.name}")
        else:
            print(f"School '{school.name}' already exists.")
        seeded_schools_map[school.name] = school

    try:
        db.session.commit()
        for name in list(seeded_schools_map.keys()): # Iterate over a copy of keys
            school_obj = seeded_schools_map[name]
            if school_obj.id is None: db.session.refresh(school_obj) # Refresh if newly added
            seeded_schools_map[name] = School.query.get(school_obj.id) # Ensure it's the attached object with ID
        print(f"School seeding committed. {len(seeded_schools_map)} schools processed/verified.")
    except Exception as e:
        db.session.rollback()
        print(f"Error seeding schools: {e}")
        current_app.logger.error(f"Error seeding schools: {e}", exc_info=True)
        return {}

    return seeded_schools_map

def seed_permissions_and_system_roles():
    """Seeds permissions and system-wide roles (e.g., SystemAdmin)."""
    print("Starting to seed permissions and system roles...")
    created_permissions = {}
    permissions_to_seed = [
        {'name': 'system:admin', 'description': 'Overall system administration capabilities.'},
        {'name': 'school:admin', 'description': 'Administer a specific school.'},
        {'name': 'user:manage', 'description': 'Ability to create, edit, and delete users.'},
        {'name': 'role:manage', 'description': 'Ability to manage roles and permissions.'},
        {'name': 'course:manage', 'description': 'Ability to manage courses.'},
        {'name': 'enrollment:manage', 'description': 'Ability to manage student enrollments.'},
    ]
    for perm_data in permissions_to_seed:
        perm = Permission.query.filter_by(name=perm_data['name']).first()
        if not perm:
            perm = Permission(name=perm_data['name'], description=perm_data['description'])
            db.session.add(perm)
            print(f"Added permission: {perm.name}")
        else:
            print(f"Permission '{perm.name}' already exists.")
        created_permissions[perm.name] = perm
    db.session.flush()

    sys_admin_role_name = "SystemAdmin"
    sys_admin_role = Role.query.filter_by(name=sys_admin_role_name, school_id=None).first()
    if not sys_admin_role:
        sys_admin_role = Role(name=sys_admin_role_name, description="System Administrator with all permissions.", school_id=None)
        db.session.add(sys_admin_role)
        print(f"Added role: {sys_admin_role_name}")
    else:
        print(f"Role '{sys_admin_role_name}' already exists.")
    db.session.flush()

    if sys_admin_role and sys_admin_role.id:
        for perm_name, perm_obj in created_permissions.items():
            if perm_obj.id:
                rp_exists = RolePermission.query.filter_by(role_id=sys_admin_role.id, permission_id=perm_obj.id).first()
                if not rp_exists:
                    rp = RolePermission(role_id=sys_admin_role.id, permission_id=perm_obj.id)
                    db.session.add(rp)
                    print(f"Linked permission '{perm_name}' to '{sys_admin_role_name}' role.")
    else:
        print(f"Warning: SystemAdmin role not found or ID missing. Cannot link permissions.")

    try:
        db.session.commit()
        print("Permissions and system roles seeding committed.")
    except Exception as e:
        db.session.rollback()
        print(f"Error seeding permissions/system roles: {e}")
        current_app.logger.error(f"Error seeding permissions/system roles: {e}", exc_info=True)
    return sys_admin_role

PERSON_SAMPLES = {
    'admin': [{"first_name": "Alice", "last_name": "AdminPrincipal", "gender": "Female"}],
    'teacher': [
        {"first_name": "Robert", "last_name": "Professeur", "gender": "Male"},
        {"first_name": "Sophie", "last_name": "Enseignante", "gender": "Female"},
        {"first_name": "David", "last_name": "Instructor", "gender": "Male"},
    ],
    'student': [
        {"first_name": "Charlie", "last_name": "Etudiant", "gender": "Male", "birthday_year": 2008},
        {"first_name": "Eve", "last_name": "Apprenante", "gender": "Female", "birthday_year": 2009},
        {"first_name": "Frank", "last_name": "Eleve", "gender": "Male", "birthday_year": 2007},
    ],
    'guardian': [{"first_name": "Isabelle", "last_name": "Parent", "gender": "Female"}]
}

def seed_persons_and_memberships(schools_map):
    """Seeds Person, User, and SchoolMembership records. Returns {school_id: {role_type: [Person objects]}}."""
    print("Starting to seed persons, users, and school memberships...")
    if not schools_map: print("No schools provided. Aborting."); return {}

    persons_by_school_and_role = {school_obj.id: {} for school_obj in schools_map.values()}
    person_c, user_c, member_c = 0, 0, 0

    for school_name, school_obj in schools_map.items():
        print(f"\nProcessing school: {school_name} (ID: {school_obj.id})")
        domain = school_obj.email.split('@')[-1] if school_obj.email and '@' in school_obj.email else f"{school_name.lower().replace(' ','')}.edu"

        for role, samples in PERSON_SAMPLES.items():
            persons_by_school_and_role[school_obj.id][role] = []
            for i, sample in enumerate(samples):
                fn_lower = sample['first_name'].lower()
                ln_lower = sample['last_name'].lower().replace(' ', '')
                email = f"{fn_lower}.{ln_lower}{i+1}@{domain}"
                username = f"{fn_lower[0]}{ln_lower}{i+1}.{school_obj.id}" # Ensure more unique username

                if Person.query.filter_by(email=email).first():
                    print(f"  Person with email {email} already exists. Skipping."); continue

                person = Person(first_name=sample["first_name"], last_name=sample["last_name"], email=email, gender=sample.get("gender"),
                                birthday=date(sample["birthday_year"], random.randint(1,12), random.randint(1,28)) if "birthday_year" in sample else None)
                db.session.add(person); person_c += 1
                try: db.session.flush()
                except Exception as e: db.session.rollback(); print(f"Err flushing P {email}: {e}. Skip."); person_c -=1; continue
                print(f"  Created Person: {person.first_name} (ID: {person.id})")
                persons_by_school_and_role[school_obj.id][role].append(person)

                if not User.query.filter_by(username=username).first():
                    user = User(person_id=person.id, username=username, password_hash=generate_password_hash(DEFAULT_ADMIN_PASSWORD))
                    db.session.add(user); user_c += 1; print(f"    Created User: {username}")

                if not SchoolMembership.query.filter_by(person_id=person.id, school_id=school_obj.id, role=role).first():
                    mem = SchoolMembership(person_id=person.id, school_id=school_obj.id, role=role, status='active', start_date=date.today())
                    db.session.add(mem); member_c +=1; print(f"    Created SchoolMembership: Role {role} at {school_obj.name}")
    try:
        db.session.commit(); print(f"\nPersons/Users/Memberships: {person_c}P, {user_c}U, {member_c}M added.")
    except Exception as e:
        db.session.rollback(); print(f"Err commit PUM: {e}"); current_app.logger.error(f"Err PUM: {e}", exc_info=True); return {}
    return persons_by_school_and_role

ACADEMIC_STRUCTURE_SAMPLES = {
    "academic_periods": [
        {"name": "2024-2025 Année Scolaire", "start_date": date(2024, 9, 2), "end_date": date(2025, 6, 27), "parent_offset": None},
        {"name": "2024-2025 Trimestre 1", "start_date": date(2024, 9, 2), "end_date": date(2024, 12, 20), "parent_offset": 0},
        {"name": "2025-2026 Année Scolaire", "start_date": date(2025, 9, 1), "end_date": date(2026, 6, 26), "parent_offset": None},
    ],
    "education_levels": [
        {"name": "Préscolaire", "type": "Cycle", "is_enrollable": 0, "parent_name": None},
        {"name": "Petite Section", "type": "Niveau", "is_enrollable": 1, "parent_name": "Préscolaire"},
        {"name": "Fondamental", "type": "Cycle", "is_enrollable": 0, "parent_name": None},
        {"name": "1ère Année Fondamentale (AF1)", "type": "Niveau", "is_enrollable": 1, "parent_name": "Fondamental"},
        {"name": "Secondaire", "type": "Cycle", "is_enrollable": 0, "parent_name": None},
        {"name": "NS1 (Secondaire 3)", "type": "Niveau", "is_enrollable": 1, "parent_name": "Secondaire"},
    ],
    "subjects": [
        {"name": "Mathématiques", "code": "MATH"}, {"name": "Français", "code": "FRAN"}, {"name": "Sciences Sociales", "code": "SOC"},
        {"name": "Sciences Expérimentales", "code": "SCI"}, {"name": "Anglais", "code": "ENG"},
    ]
}

def seed_academic_structures_for_schools(schools_map):
    """Seeds AcademicPeriod, EducationLevel, Subject for each school. Returns {school_id: {type: [objs] or {name:obj}}}."""
    print("Starting to seed academic structures for schools...")
    if not schools_map: print("No schools. Aborting."); return {}
    all_s_structs = {}
    for s_name, s_obj in schools_map.items():
        print(f"\nStructures for school: {s_name} (ID: {s_obj.id})")
        s_id = s_obj.id
        curr_s_structs = {"academic_periods": [], "education_levels": {}, "subjects": {}}

        # Academic Periods
        created_aps = []
        for i, ap_data in enumerate(ACADEMIC_STRUCTURE_SAMPLES["academic_periods"]):
            p_id = None
            if ap_data["parent_offset"] is not None and 0 <= i - ap_data["parent_offset"] -1 < len(created_aps):
                p_id = created_aps[i - ap_data["parent_offset"] -1].id
            ap = AcademicPeriod.query.filter_by(name=ap_data["name"], school_id=s_id).first()
            if not ap:
                ap = AcademicPeriod(name=ap_data["name"], school_id=s_id, start_date=ap_data["start_date"], end_date=ap_data["end_date"], parent_id=p_id)
                db.session.add(ap); print(f"  Added AP: {ap.name}")
            created_aps.append(ap)
        curr_s_structs["academic_periods"] = created_aps
        db.session.flush()

        # Education Levels
        for el_data in ACADEMIC_STRUCTURE_SAMPLES["education_levels"]:
            p_lvl_id = curr_s_structs["education_levels"].get(el_data["parent_name"], None)
            p_lvl_id = p_lvl_id.id if p_lvl_id else None
            el = EducationLevel.query.filter_by(name=el_data["name"], school_id=s_id).first()
            if not el:
                el = EducationLevel(name=el_data["name"], school_id=s_id, level_type_name=el_data["type"], parent_id=p_lvl_id, is_enrollable=el_data["is_enrollable"])
                db.session.add(el); print(f"  Added EL: {el.name}")
            curr_s_structs["education_levels"][el.name] = el
        db.session.flush()

        # Subjects
        for subj_data in ACADEMIC_STRUCTURE_SAMPLES["subjects"]:
            subj = Subject.query.filter_by(name=subj_data["name"], school_id=s_id).first()
            if not subj:
                subj = Subject(name=subj_data["name"], school_id=s_id, code=subj_data["code"])
                db.session.add(subj); print(f"  Added Subject: {subj.name}")
            curr_s_structs["subjects"][subj.name] = subj
        all_s_structs[s_id] = curr_s_structs
    try: db.session.commit(); print("\nAcademic structures committed.")
    except Exception as e: db.session.rollback(); print(f"Err commit AS: {e}"); return {}
    return all_s_structs

COURSE_SAMPLES_PER_LEVEL_SUBJECT = {
    "1ère Année Fondamentale": {"Mathématiques": "pour AF1", "Français": "Communication AF1"},
    "NS1": {"Mathématiques": "Algèbre NS1", "Philosophie": "Philo NS1"}
}

def seed_courses_with_teachers(all_schools_structures, persons_by_school_and_role):
    """Seeds courses, assigning teachers. Returns {school_id: [Course objs]}."""
    print("Starting to seed courses with teachers...")
    if not all_schools_structures or not persons_by_school_and_role: print("Missing data. Abort course seed."); return {}

    all_seeded_courses = {}
    course_c = 0
    for s_id, structs in all_schools_structures.items():
        s_obj = School.query.get(s_id)
        print(f"\nCourses for school: {s_obj.name}")
        curr_s_courses = []
        s_teachers = persons_by_school_and_role.get(s_id, {}).get('teacher', [])
        if not s_teachers: print(f"  Warn: No teachers for {s_obj.name}.")

        ap = next((p for p in structs["academic_periods"] if "Année Scolaire" in p.name), structs["academic_periods"][0] if structs["academic_periods"] else None)
        if not ap: print(f"  Warn: No AP for {s_obj.name}."); continue

        for lvl_pattern, subj_map in COURSE_SAMPLES_PER_LEVEL_SUBJECT.items():
            lvl_obj = next((l for n,l in structs["education_levels"].items() if lvl_pattern in n), None)
            if not lvl_obj: continue
            for subj_pattern, name_sfx in subj_map.items():
                subj_obj = next((s for n,s in structs["subjects"].items() if subj_pattern in n), None)
                if not subj_obj: continue
                c_name = f"{subj_obj.name} - {name_sfx} ({ap.name.split(' ')[0]})"
                if NewCourse.query.filter_by(name=c_name, school_id=s_id).first():
                    print(f"  Course '{c_name}' exists."); curr_s_courses.append(NewCourse.query.filter_by(name=c_name, school_id=s_id).first()); continue

                teacher = random.choice(s_teachers) if s_teachers else None
                course = NewCourse(name=c_name, school_id=s_id, academic_period_id=ap.id, subject_id=subj_obj.id,
                                   education_level_id=lvl_obj.id, teacher_person_id=teacher.id if teacher else None,
                                   description=f"Seeded course: {c_name}")
                db.session.add(course); course_c += 1; curr_s_courses.append(course)
                t_name = f"{teacher.first_name} {teacher.last_name}" if teacher else "N/A"
                print(f"  Added Course: {course.name} (Teacher: {t_name})")
        all_seeded_courses[s_id] = curr_s_courses
    try: db.session.commit(); print(f"\nCourse seeding: {course_c} added.")
    except Exception as e: db.session.rollback(); print(f"Err commit C: {e}"); return {}
    return all_seeded_courses

def seed_enrollments(all_seeded_courses, persons_by_school_and_role):
    """Seeds enrollments for students in courses."""
    print("Starting to seed enrollments...")
    if not all_seeded_courses or not persons_by_school_and_role: print("Missing data. Abort enroll seed."); return
    enroll_c = 0
    for s_id, courses_in_s in all_seeded_courses.items():
        if not courses_in_s: continue
        s_students = persons_by_school_and_role.get(s_id, {}).get('student', [])
        if not s_students: print(f"  Warn: No students for school ID {s_id}."); continue
        print(f"\nEnrollments for school ID: {s_id}")
        for std_obj in s_students:
            num_to_enroll = random.randint(1, min(len(courses_in_s), 2))
            to_enroll_in = random.sample(courses_in_s, num_to_enroll)
            for crs_obj in to_enroll_in:
                if CourseEnrollment.query.filter_by(student_person_id=std_obj.id, course_id=crs_obj.id).first():
                    print(f"  {std_obj.first_name} already in {crs_obj.name}."); continue
                enroll = CourseEnrollment(student_person_id=std_obj.id, course_id=crs_obj.id, school_id=s_id, enrollment_date=date.today(), status='enrolled')
                db.session.add(enroll); enroll_c +=1
                print(f"  Enrolled {std_obj.first_name} in '{crs_obj.name}'.")
    try: db.session.commit(); print(f"\nEnrollment seeding: {enroll_c} created.")
    except Exception as e: db.session.rollback(); print(f"Err commit E: {e}")

def create_admin_user_if_not_exists(username=DEFAULT_ADMIN_USERNAME, password=DEFAULT_ADMIN_PASSWORD, email=DEFAULT_ADMIN_EMAIL, first_name="Sys", last_name="Admin"):
    """Creates a default SYSTEM admin Person and User account."""
    print(f"Checking for SYSTEM admin user: {username}...")
    admin_user = User.query.filter_by(username=username).first()
    if admin_user: print(f"SYSTEM Admin user '{username}' exists."); return admin_user, Person.query.get(admin_user.person_id)

    sys_admin_role = Role.query.filter_by(name="SystemAdmin", school_id=None).first()
    if not sys_admin_role:
        print("SystemAdmin role not found. Seeding permissions/roles first."); sys_admin_role = seed_permissions_and_system_roles()
        if not sys_admin_role: print("Failed to create SystemAdmin role. Cannot create SysAdmin user."); return None, None

    print(f"SYSTEM Admin user '{username}' not found. Creating...")
    try:
        admin_person = Person.query.filter_by(email=email).first()
        if not admin_person:
            admin_person = Person(first_name=first_name, last_name=last_name, email=email)
            db.session.add(admin_person); db.session.flush(); print(f"Created Person for SYSTEM admin: {email}")

        admin_user = User(username=username, password_hash=generate_password_hash(password), person_id=admin_person.id, is_active_user=1)
        db.session.add(admin_user); db.session.flush(); print(f"Created User for SYSTEM admin: {username}")

        if sys_admin_role and not UserRole.query.filter_by(user_id=admin_user.id, role_id=sys_admin_role.id).first():
            db.session.add(UserRole(user_id=admin_user.id, role_id=sys_admin_role.id)); print(f"Assigned SystemAdmin role to {username}.")

        db.session.commit(); print(f"SYSTEM Admin user {username} created."); return admin_user, admin_person
    except Exception as e:
        db.session.rollback(); print(f"Error creating SYSTEM admin: {e}"); current_app.logger.error(f"Error SYSTEM admin: {e}", exc_info=True); return None, None

def register_cli_commands(app):
    @app.cli.command('seed-all')
    def seed_all_command():
        """Seeds all initial data comprehensively."""
        with app.app_context():
            print("--- STARTING COMPREHENSIVE SEEDING ---")
            seed_message_templates()
            seed_permissions_and_system_roles()

            seeded_schools_map = seed_schools()
            if not seeded_schools_map: print("CRITICAL: School seeding failed. Aborting."); return

            persons_map = seed_persons_and_memberships(seeded_schools_map)
            if not persons_map: print("Warning: Person/membership seeding failed/empty."); # Allow continue

            academic_structures = seed_academic_structures_for_schools(seeded_schools_map)
            if not academic_structures: print("Warning: Academic structure seeding failed/empty."); # Allow continue

            courses_map = seed_courses_with_teachers(academic_structures, persons_map)
            if not courses_map: print("Warning: Course seeding failed/empty."); # Allow continue

            seed_enrollments(courses_map, persons_map)

            create_admin_user_if_not_exists()
            print("\n--- ALL SEEDING TASKS COMPLETE ---")

    @app.cli.command('seed-templates')
    def seed_templates_command():
        """Seeds the database with default message templates."""
        with app.app_context(): seed_message_templates()

    @app.cli.command('seed-core')
    def seed_core_command():
        """Seeds system-wide permissions and roles."""
        with app.app_context(): seed_permissions_and_system_roles()

    @app.cli.command('create-default-admin')
    def create_default_admin_command():
        """Creates the default admin user if it doesn't exist."""
        with app.app_context(): create_admin_user_if_not_exists()

# Example: from pakmo.utils.seed_data import seed_message_templates; seed_message_templates()
# In __init__.py: from .utils import seed_data; seed_data.register_cli_commands(app)
