from pakmo.models import (MessageTemplate, School, Permission, Role, RolePermission,
                        Person, User, UserRole, AcademicPeriod, EducationLevel, Subject,
                        Course as NewCourse) # NewCourse is the alias for the new Course model
from pakmo import db
from flask import current_app
from werkzeug.security import generate_password_hash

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
                db.session.commit()
                print(f"Added template: {template_data['name']}")
                count_added += 1
            except Exception as e:
                db.session.rollback()
                print(f"Error adding template {template_data['name']}: {e}")
                current_app.logger.error(f"Error adding template {template_data['name']}: {e}")
        else:
            print(f"Template already exists: {template_data['name']}")
            count_existed += 1

    print(f"Seeding complete. Added: {count_added}, Already Existed: {count_existed}")
    return count_added, count_existed

DEFAULT_SCHOOL_NAME = "Default Pakmo School"
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_EMAIL = "admin@example.com" # For Person.email
DEFAULT_ADMIN_PASSWORD = "password" # Change in production!

def seed_core_data():
    """Seeds core data like default school, permissions, and system admin role."""
    print("Starting to seed core data...")

    # 1. Default School
    default_school = School.query.filter_by(name=DEFAULT_SCHOOL_NAME).first()
    if not default_school:
        default_school = School(name=DEFAULT_SCHOOL_NAME, email=f"info@{DEFAULT_SCHOOL_NAME.lower().replace(' ', '')}.com")
        db.session.add(default_school)
        print(f"Added default school: {DEFAULT_SCHOOL_NAME}")
    else:
        print(f"Default school '{DEFAULT_SCHOOL_NAME}' already exists.")

    # 2. Permissions
    permissions_to_seed = [
        {'name': 'admin:access', 'description': 'General access to admin sections.'},
        {'name': 'user:manage', 'description': 'Ability to create, edit, and delete users.'},
        {'name': 'role:manage', 'description': 'Ability to manage roles and permissions.'},
        # Add more granular permissions as needed for other modules later
    ]
    created_permissions = {}
    for perm_data in permissions_to_seed:
        perm = Permission.query.filter_by(name=perm_data['name']).first()
        if not perm:
            perm = Permission(name=perm_data['name'], description=perm_data['description'])
            db.session.add(perm)
            print(f"Added permission: {perm.name}")
        else:
            print(f"Permission '{perm.name}' already exists.")
        created_permissions[perm.name] = perm

    # 3. SystemAdmin Role (System-wide, so school_id is None)
    sys_admin_role = Role.query.filter_by(name="SystemAdmin", school_id=None).first()
    if not sys_admin_role:
        sys_admin_role = Role(name="SystemAdmin", description="System Administrator with all permissions.", school_id=None)
        db.session.add(sys_admin_role)
        print("Added SystemAdmin role.")
    else:
        print("SystemAdmin role already exists.")

    db.session.flush() # Ensure role and permissions have IDs before linking

    # 4. Link Permissions to SystemAdmin Role
    if sys_admin_role and created_permissions:
        for perm_name, perm_obj in created_permissions.items():
            rp_exists = RolePermission.query.filter_by(role_id=sys_admin_role.id, permission_id=perm_obj.id).first()
            if not rp_exists:
                rp = RolePermission(role_id=sys_admin_role.id, permission_id=perm_obj.id)
                db.session.add(rp)
                print(f"Linked permission '{perm_name}' to SystemAdmin role.")
            else:
                print(f"Permission '{perm_name}' already linked to SystemAdmin role.")

    try:
        db.session.commit()
        print("Core data seeding committed.")
    except Exception as e:
        db.session.rollback()
        print(f"Error seeding core data: {e}")
        current_app.logger.error(f"Error seeding core data: {e}", exc_info=True)

    return default_school, sys_admin_role


def create_admin_user_if_not_exists(username=DEFAULT_ADMIN_USERNAME,
                                    password=DEFAULT_ADMIN_PASSWORD,
                                    email=DEFAULT_ADMIN_EMAIL,
                                    first_name="Admin", last_name="User"):
    """Creates a default admin Person and User account if it doesn't exist and assigns SystemAdmin role."""
    print(f"Checking for admin user: {username}...")
    admin_user = User.query.filter_by(username=username).first()
    if admin_user:
        print(f"Admin user '{username}' already exists.")
        return admin_user, None # Return existing user and no new person

    # Ensure SystemAdmin role exists (it should if seed_core_data ran)
    sys_admin_role = Role.query.filter_by(name="SystemAdmin", school_id=None).first()
    if not sys_admin_role:
        print("SystemAdmin role not found. Please seed core data first.")
        # Optionally, call seed_core_data here or raise an error
        _, sys_admin_role = seed_core_data() # Try to seed it
        if not sys_admin_role:
             print("Failed to create SystemAdmin role. Admin user cannot be created with this role.")
             return None, None


    print(f"Admin user '{username}' not found. Creating...")
    try:
        admin_person = Person.query.filter_by(email=email).first()
        if not admin_person:
            admin_person = Person(
                first_name=first_name,
                last_name=last_name,
                email=email
                # Other Person fields can be defaults or set later
            )
            db.session.add(admin_person)
            db.session.flush() # Get admin_person.id
            print(f"Created Person for admin: {email}")
        else:
            print(f"Person with email {email} already exists. Linking admin user to this person.")

        hashed_password = generate_password_hash(password)
        admin_user = User(
            username=username,
            password_hash=hashed_password,
            person_id=admin_person.id,
            is_active_user=1
        )
        db.session.add(admin_user)
        db.session.flush() # Get admin_user.id
        print(f"Created User account for admin: {username}")

        # Assign SystemAdmin role
        if sys_admin_role:
            user_role_link = UserRole.query.filter_by(user_id=admin_user.id, role_id=sys_admin_role.id).first()
            if not user_role_link:
                user_role_link = UserRole(user_id=admin_user.id, role_id=sys_admin_role.id)
                db.session.add(user_role_link)
                print(f"Assigned SystemAdmin role to {username}.")

        db.session.commit()
        print(f"Admin user {username} created and committed successfully.")
        return admin_user, admin_person
    except Exception as e:
        db.session.rollback()
        print(f"Error creating admin user {username}: {e}")
        current_app.logger.error(f"Error creating admin user {username}: {e}", exc_info=True)
        return None, None

def seed_academic_data():
    """Seeds basic academic data like academic periods, education levels, and subjects."""
    print("Starting to seed academic data...")

    default_school = School.query.filter_by(name=DEFAULT_SCHOOL_NAME).first()
    if not default_school:
        print(f"Default school '{DEFAULT_SCHOOL_NAME}' not found. Please seed core data first or ensure it exists.")
        # Optionally create it here if that's desired behavior
        # default_school, _ = seed_core_data() # This might re-run other core seeding
        # if not default_school:
        #     print("Failed to create/find default school. Aborting academic data seeding.")
        #     return
        print("Attempting to create default school as part of academic seeding...")
        default_school = School(name=DEFAULT_SCHOOL_NAME, email=f"info@{DEFAULT_SCHOOL_NAME.lower().replace(' ', '')}.com")
        db.session.add(default_school)
        try:
            db.session.commit() # Commit school so it has an ID
            print(f"Created default school: {DEFAULT_SCHOOL_NAME} during academic seed.")
        except Exception as e:
            db.session.rollback()
            print(f"Failed to create default school: {e}. Aborting academic data seeding.")
            return


    # 1. Academic Period
    ap_name = "2024-2025 Academic Year"
    academic_period = AcademicPeriod.query.filter_by(name=ap_name, school_id=default_school.id).first()
    if not academic_period:
        from datetime import date # Ensure date is imported
        academic_period = AcademicPeriod(
            name=ap_name,
            school_id=default_school.id,
            start_date=date(2024, 9, 1),
            end_date=date(2025, 6, 30)
        )
        db.session.add(academic_period)
        print(f"Added Academic Period: {ap_name}")
    else:
        print(f"Academic Period '{ap_name}' already exists for {default_school.name}.")

    # 2. Education Levels
    levels_to_seed = [
        {"name": "Fondamental", "type": "Cycle", "school_id": default_school.id, "is_enrollable": 0, "parent_name": None},
        {"name": "1ère Année Fondamentale", "type": "Niveau", "school_id": default_school.id, "is_enrollable": 1, "parent_name": "Fondamental"},
        {"name": "Secondaire", "type": "Cycle", "school_id": default_school.id, "is_enrollable": 0, "parent_name": None},
        {"name": "NS1", "type": "Niveau", "school_id": default_school.id, "is_enrollable": 1, "parent_name": "Secondaire"},
    ]
    created_levels = {}
    for level_data in levels_to_seed:
        parent_level_id = None
        if level_data["parent_name"]:
            parent_obj = created_levels.get(level_data["parent_name"]) # Check already created ones this session
            if not parent_obj: # Query DB if not in current batch (e.g. if run multiple times)
                 parent_obj = EducationLevel.query.filter_by(name=level_data["parent_name"], school_id=default_school.id).first()
            if parent_obj:
                parent_level_id = parent_obj.id
            else:
                print(f"Warning: Parent level '{level_data['parent_name']}' not found for '{level_data['name']}'. Setting as top-level.")

        level = EducationLevel.query.filter_by(name=level_data["name"], school_id=level_data["school_id"]).first()
        if not level:
            level = EducationLevel(
                name=level_data["name"],
                school_id=level_data["school_id"],
                level_type_name=level_data["type"],
                parent_id=parent_level_id,
                is_enrollable=level_data["is_enrollable"]
            )
            db.session.add(level)
            print(f"Added Education Level: {level.name}")
        else:
            print(f"Education Level '{level.name}' already exists for {default_school.name}.")
        created_levels[level.name] = level # Store for parent lookup within this seeding session

    # 3. Subjects
    subjects_to_seed = [
        {"name": "Mathématiques", "code": "MATH", "school_id": default_school.id},
        {"name": "Histoire", "code": "HIST", "school_id": default_school.id},
        {"name": "Français", "code": "FRAN", "school_id": default_school.id},
    ]
    created_subjects = {}
    for subject_data in subjects_to_seed:
        subject = Subject.query.filter_by(name=subject_data["name"], school_id=subject_data["school_id"]).first()
        if not subject:
            subject = Subject(
                name=subject_data["name"],
                school_id=subject_data["school_id"],
                code=subject_data["code"]
            )
            db.session.add(subject)
            print(f"Added Subject: {subject.name}")
        else:
            print(f"Subject '{subject.name}' already exists for {default_school.name}.")
        created_subjects[subject.name] = subject

    # 4. Optional: Sample Course
    # Ensure prerequisite data is available
    if academic_period and created_subjects.get("Mathématiques") and created_levels.get("1ère Année Fondamentale"):
        course_name = "Mathématiques - 1ère Année Fondamentale 2024-2025"
        course = NewCourse.query.filter_by(name=course_name, school_id=default_school.id).first()
        if not course:
            course = NewCourse(
                name=course_name,
                school_id=default_school.id,
                academic_period_id=academic_period.id,
                subject_id=created_subjects["Mathématiques"].id,
                education_level_id=created_levels["1ère Année Fondamentale"].id,
                description="Introduction aux mathématiques pour la 1ère année fondamentale."
                # teacher_person_id could be set if a teacher Person is seeded/available
            )
            db.session.add(course)
            print(f"Added sample Course: {course.name}")
        else:
            print(f"Sample Course '{course.name}' already exists.")

    try:
        db.session.commit()
        print("Academic data seeding committed.")
    except Exception as e:
        db.session.rollback()
        print(f"Error seeding academic data: {e}")
        current_app.logger.error(f"Error seeding academic data: {e}", exc_info=True)


def register_cli_commands(app):
    @app.cli.command('seed-all')
    def seed_all_command():
        """Seeds all initial data: message templates, core data, academic data, and default admin."""
        with app.app_context():
            print("--- Seeding Message Templates ---")
            seed_message_templates()
            print("\n--- Seeding Core Data (School, Permissions, Roles) ---")
            seed_core_data()
            print("\n--- Seeding Academic Data ---")
            seed_academic_data()
            print("\n--- Ensuring Default Admin User ---")
            create_admin_user_if_not_exists()
            print("\n--- All seeding tasks complete. ---")

    @app.cli.command('seed-templates')
    def seed_templates_command():
        """Seeds the database with default message templates."""
        with app.app_context(): # Ensure we are in app context for db operations
            seed_message_templates()

    @app.cli.command('seed-core')
    def seed_core_command():
        """Seeds core school, permissions, and roles."""
        with app.app_context():
            seed_core_data()

    @app.cli.command('create-default-admin')
    def create_default_admin_command():
        """Creates the default admin user if it doesn't exist."""
        with app.app_context():
            create_admin_user_if_not_exists()


# Example of how to potentially call this from flask shell:
# from pakmo.utils.seed_data import seed_message_templates
# seed_message_templates()
#
# To make it callable via `flask seed-templates`, add to your app factory in __init__.py:
# from .utils import seed_data
# seed_data.register_cli_commands(app)
