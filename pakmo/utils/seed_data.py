from pakmo.models import (MessageTemplate, School, Permission, Role, RolePermission,
                        Person, User, UserRole, AcademicPeriod, EducationLevel, Subject,
                        Course as NewCourse, SchoolMembership, CourseEnrollment, CourseSection, # Added CourseSection
                        GradeScale, GradeScaleLevel, EvaluationType, CourseEvaluation, StudentGrade)
from pakmo import db
from flask import current_app
from werkzeug.security import generate_password_hash
import random
from datetime import date, timedelta

# --- Default Templates ---
DEFAULT_TEMPLATES = [
    {"name": "action_needed_activity_gap_gt_14", "text": "Hi {{first_name}}...", "description": "..."},
    # ... (other templates)
    {"name": "action_needed_general_checkin", "text": "Hi {{first_name}}...", "description": "General check-in."}
]
def seed_message_templates():
    print("Seeding message templates...")
    for data in DEFAULT_TEMPLATES:
        if not MessageTemplate.query.filter_by(name=data["name"]).first():
            try: db.session.add(MessageTemplate(**data)); db.session.commit()
            except Exception as e: db.session.rollback(); print(f"Err TPL {data['name']}: {e}")
    print("Message templates seeding done.")

# --- School & System Config ---
SCHOOLS_TO_SEED = [
    {"name": "Académie Soleil Levant", "motto": "Illuminating Minds", "email_domain": "soleillevant.edu.ht"},
    {"name": "École Vision Claire", "motto": "Clarity in Education", "email_domain": "visionclaire.edu.ht"},
]
DEFAULT_ADMIN_USERNAME = "sysadmin"; DEFAULT_ADMIN_EMAIL = "sysadmin@pakmo.app"; DEFAULT_ADMIN_PASSWORD = "password"

def seed_schools():
    print("Seeding schools...")
    schools_map = {}
    for data in SCHOOLS_TO_SEED:
        s = School.query.filter_by(name=data["name"]).first()
        if not s: s = School(name=data["name"], motto=data.get("motto"), email=f"info@{data['email_domain']}"); db.session.add(s)
        schools_map[s.name] = s
    try: db.session.commit(); [db.session.refresh(obj) for obj in schools_map.values() if obj.id is None]; print("Schools committed.")
    except Exception as e: db.session.rollback(); print(f"Err Schools: {e}"); return {}
    return {name: School.query.get(obj.id) for name, obj in schools_map.items()} # Ensure attached objects

def seed_permissions_and_system_roles():
    print("Seeding permissions & system roles...")
    perms = {}; p_data = [
        {'name': 'system:admin', 'desc': 'Overall system admin.'},{'name': 'school:admin', 'desc': 'School admin.'},
        {'name': 'user:manage', 'desc': 'Manage users.'},{'name': 'role:manage', 'desc': 'Manage roles.'},
        {'name': 'course:manage', 'desc': 'Manage courses.'},{'name': 'enrollment:manage', 'desc': 'Manage enrollments.'},
        {'name': 'grading:manage', 'desc': 'Manage grading.'}, {'name': 'section:manage', 'desc': 'Manage course sections.'}
    ]
    for pd in p_data:
        p = Permission.query.filter_by(name=pd['name']).first()
        if not p: p = Permission(name=pd['name'], description=pd['desc']); db.session.add(p)
        perms[p.name] = p
    db.session.flush()
    role = Role.query.filter_by(name="SystemAdmin", school_id=None).first()
    if not role: role = Role(name="SystemAdmin", description="System Admin", school_id=None); db.session.add(role)
    db.session.flush()
    if role and role.id:
        for p_obj in perms.values():
            if p_obj.id and not RolePermission.query.filter_by(role_id=role.id, permission_id=p_obj.id).first():
                db.session.add(RolePermission(role_id=role.id, permission_id=p_obj.id))
    try: db.session.commit(); print("Permissions & system roles committed.")
    except Exception as e: db.session.rollback(); print(f"Err Perm/Roles: {e}")
    return role

PERSON_SAMPLES = {'admin': [{"fn": "Alice", "ln": "Adm"}],'teacher': [{"fn": "Robert", "ln": "Prof"}, {"fn": "Sophie", "ln": "Tea"}],'student': [{"fn": "Charlie", "ln": "Stu", "by":2008}, {"fn": "Eve", "ln": "Lrn", "by":2009}]}
def seed_persons_users_memberships(schools_map):
    print("Seeding persons, users, memberships...")
    if not schools_map: return {}
    persons_map = {s.id: {r: [] for r in PERSON_SAMPLES} for s in schools_map.values()}
    for s_name, s_obj in schools_map.items():
        domain = s_obj.email.split('@')[-1]; s_id = s_obj.id
        for role, samples in PERSON_SAMPLES.items():
            for i, ps in enumerate(samples):
                email = f"{ps['fn'].lower()}.{ps['ln'].lower()}{i}@{domain}"
                uname = f"{ps['fn'][0].lower()}{ps['ln'].lower()}{i}.{s_id}"
                p = Person.query.filter_by(email=email).first()
                if not p: p = Person(first_name=ps['fn'], last_name=ps['ln'], email=email, birthday=date(ps['by'],random.randint(1,12),random.randint(1,28)) if 'by' in ps else None); db.session.add(p)
                try: db.session.flush()
                except: db.session.rollback(); print(f"Err P {email}. Skip."); continue
                persons_map[s_id][role].append(p)
                if not User.query.filter_by(username=uname).first(): db.session.add(User(person_id=p.id, username=uname, password_hash=generate_password_hash(DEFAULT_ADMIN_PASSWORD)))
                if not SchoolMembership.query.filter_by(person_id=p.id, school_id=s_id, role=role).first():
                    db.session.add(SchoolMembership(person_id=p.id, school_id=s_id, role=role, status='active', start_date=date.today()))
    try: db.session.commit(); print("Persons, users, memberships committed.")
    except Exception as e: db.session.rollback(); print(f"Err PUM: {e}"); return {}
    return persons_map

ACADEMIC_SAMPLES = {"ap": [{"n": "AY 24-25", "sd": date(2024,9,2), "ed": date(2025,6,27)}, {"n": "T1 24-25", "po":0, "sd":date(2024,9,2), "ed":date(2024,12,20)}],
                    "el": [{"n": "Cycle Fond.", "t":"Cycle"}, {"n": "AF1", "t":"Niveau", "pn":"Cycle Fond.", "ie":1}],
                    "subj": [{"n": "Maths", "c":"MTH"}, {"n": "Français", "c":"FRN"}]}
def seed_academic_structures(schools_map):
    print("Seeding academic structures...")
    if not schools_map: return {}
    structs = {s.id: {"ap": [], "el": {}, "subj": {}} for s in schools_map.values()}
    for s_obj in schools_map.values():
        s_id = s_obj.id; aps = []
        for i, ad in enumerate(ACADEMIC_SAMPLES["ap"]):
            p_id=aps[i-ad["po"]-1].id if ad.get("po") is not None and 0<=i-ad["po"]-1<len(aps) else None
            o=AcademicPeriod.query.filter_by(name=ad["n"],school_id=s_id).first()
            if not o: o=AcademicPeriod(name=ad["n"],school_id=s_id,start_date=ad["sd"],end_date=ad["ed"],parent_id=p_id); db.session.add(o)
            aps.append(o)
        structs[s_id]["ap"]=aps; db.session.flush()
        for ed in ACADEMIC_SAMPLES["el"]:
            p_lvl=structs[s_id]["el"].get(ed.get("pn")); p_id=p_lvl.id if p_lvl else None
            o=EducationLevel.query.filter_by(name=ed["n"],school_id=s_id).first()
            if not o: o=EducationLevel(name=ed["n"],school_id=s_id,level_type_name=ed["t"],parent_id=p_id,is_enrollable=ed.get("ie",0)); db.session.add(o)
            structs[s_id]["el"][o.name]=o; db.session.flush()
        for sd in ACADEMIC_SAMPLES["subj"]:
            o=Subject.query.filter_by(name=sd["n"],school_id=s_id).first()
            if not o: o=Subject(name=sd["n"],school_id=s_id,code=sd["c"]); db.session.add(o)
            structs[s_id]["subj"][o.name]=o
    try: db.session.commit(); print("Academic structures committed.")
    except Exception as e: db.session.rollback(); print(f"Err AS: {e}"); return {}
    return structs

GRADING_SAMPLES = {"gs": [{"n": "A-F", "st": "letter", "sys": True, "lvl": [{"label": "A","numeric_value":4.0,"min_score_inclusive":90}, {"label": "F","numeric_value":0.0,"max_score_exclusive":60,"is_passing_grade":False}]}],
                   "et": [{"n": "Final Exam", "sys": True, "dw": 0.5}, {"n": "Homework", "sys": True, "dw":0.5}]}
def seed_grading_infra(schools_map):
    print("Seeding grading infrastructure...")
    s_id_0 = list(schools_map.values())[0].id if schools_map else None
    scales, ev_types = {}, {}
    for gd in GRADING_SAMPLES["gs"]:
        s_id = None if gd.get("sys") else s_id_0
        o = GradeScale.query.filter_by(name=gd["n"], school_id=s_id).first()
        if not o:
            o = GradeScale(name=gd["n"], scale_type=gd["st"], school_id=s_id); db.session.add(o); db.session.flush()
            for ld_item in gd["lvl"]: db.session.add(GradeScaleLevel(grade_scale_id=o.id, **ld_item))
        scales[(s_id, o.name)] = o
    for etd in GRADING_SAMPLES["et"]:
        s_id = None if etd.get("sys") else s_id_0
        o = EvaluationType.query.filter_by(name=etd["n"], school_id=s_id).first()
        if not o: o = EvaluationType(name=etd["n"], default_weight=etd.get("dw"), school_id=s_id); db.session.add(o)
        ev_types[(s_id, o.name)] = o
    try: db.session.commit(); print("Grading infra committed.")
    except Exception as e: db.session.rollback(); print(f"Err GI: {e}")
    return scales, ev_types

COURSE_SAMPLES = {"AF1": {"Maths": "Intro", "Français": "Comm"}}
# This function now returns a map of {school_id: {"courses": [course_obj,...], "sections": {course_id: [section_obj,...]}, "enrollments": [enroll_obj,...]}}
def seed_courses_sections_enrolls_grades(s_map, aca_structs, p_map, gr_scales, ev_types):
    print("Seeding CSEG (Courses, Sections, Evals, Enrolls, Grades)...")
    if not all([s_map, aca_structs, p_map, gr_scales, ev_types]): print("Missing data. Abort CSEG."); return {}

    output_data = {s_obj.id: {"courses": [], "sections": {}, "enrollments": [], "evaluations": {}} for s_obj in s_map.values()} # Corrected key to s_obj.id
    gs_main = next((s for k,s in gr_scales.items() if k[1]=="A-F"), list(gr_scales.values())[0] if gr_scales else None)
    et_main = next((t for k,t in ev_types.items() if k[1]=="Final Exam"), list(ev_types.values())[0] if ev_types else None)

    for s_id, structs in aca_structs.items():
        s_obj = School.query.get(s_id); print(f"\nCEESG for {s_obj.name}")
        teachers = p_map.get(s_id,{}).get('teacher',[]); students = p_map.get(s_id,{}).get('student',[])
        ap = next((p for p in structs["ap"] if "Année" in p.name), structs["ap"][0] if structs["ap"] else None)
        if not ap: continue
        output_data[s_id]["sections"] = {} # course_id -> [sections]
        output_data[s_id]["evaluations"] = {} # course_id -> [evaluations]


        for lvl_p, subj_map in COURSE_SAMPLES.items():
            lvl = next((l for n,l in structs["el"].items() if lvl_p in n),None)
            if not lvl: continue
            for subj_p, name_sfx in subj_map.items():
                subj = next((s for n,s in structs["subj"].items() if subj_p in n),None)
                if not subj: continue
                cname = f"{subj.name} {name_sfx} ({ap.name.split(' ')[0]})"
                course = NewCourse.query.filter_by(name=cname, school_id=s_id).first()
                tchr = random.choice(teachers) if teachers else None
                if not course:
                    course = NewCourse(name=cname,school_id=s_id,academic_period_id=ap.id,subject_id=subj.id,education_level_id=lvl.id,teacher_person_id=tchr.id if tchr else None)
                    db.session.add(course); db.session.flush(); print(f"  Added Course: {cname}")
                output_data[s_id]["courses"].append(course)
                output_data[s_id]["sections"][course.id] = []
                output_data[s_id]["evaluations"][course.id] = []

                # Create a Section for this course
                section_id_str = "S1"
                section = CourseSection.query.filter_by(course_id=course.id, section_identifier=section_id_str).first()
                if not section:
                    section = CourseSection(course_id=course.id, school_id=s_id, academic_period_id=ap.id,
                                            section_identifier=section_id_str, teacher_person_id=tchr.id if tchr else None,
                                            status='active', location="Room A1")
                    db.session.add(section); db.session.flush(); print(f"    Added Section: {section_id_str}")
                output_data[s_id]["sections"][course.id].append(section)

                # Create an Evaluation for this course
                if et_main and course.id:
                    eval_name = f"Final Exam - {cname}"
                    ceval = CourseEvaluation.query.filter_by(name=eval_name, course_id=course.id).first()
                    if not ceval:
                        ceval = CourseEvaluation(course_id=course.id,evaluation_type_id=et_main.id,name=eval_name,max_score=100,weight_in_course=1.0,grade_scale_id=gs_main.id if gs_main else None, due_date=ap.end_date-timedelta(days=7))
                        db.session.add(ceval); db.session.flush(); print(f"    Added Eval: {eval_name}")
                    output_data[s_id]["evaluations"][course.id].append(ceval)

                    # Enroll students into the SECTION and add grades
                    for std in random.sample(students, min(len(students),2)):
                        enr = CourseEnrollment.query.filter_by(student_person_id=std.id, course_section_id=section.id).first()
                        if not enr:
                            enr = CourseEnrollment(student_person_id=std.id,course_id=course.id, course_section_id=section.id, school_id=s_id,status='enrolled', enrollment_date=date.today())
                            db.session.add(enr); db.session.flush(); print(f"      Enrolled {std.first_name} in Section {section.section_identifier}")
                        output_data[s_id]["enrollments"].append(enr)

                        if gs_main and enr.id and ceval.id and not StudentGrade.query.filter_by(course_enrollment_id=enr.id, course_evaluation_id=ceval.id).first():
                            gsl = random.choice(gs_main.grade_scale_levels.all()) if gs_main.grade_scale_levels.count() else None
                            score = gsl.min_score_inclusive + random.uniform(0,5) if gsl and gsl.min_score_inclusive is not None else random.randint(55,95)
                            db.session.add(StudentGrade(course_enrollment_id=enr.id,course_evaluation_id=ceval.id,grade_scale_level_id=gsl.id if gsl else None,numeric_score=score, graded_by_person_id=tchr.id if tchr else None))
                            print(f"        Added Grade for {std.first_name} for {ceval.name}")
    try: db.session.commit(); print("CSEG committed.")
    except Exception as e: db.session.rollback(); print(f"Err CSEG: {e}")
    return output_data

def create_admin_user_if_not_exists():
    print("Checking SysAdmin...")
    # ... (implementation mostly unchanged) ...
    if User.query.filter_by(username=DEFAULT_ADMIN_USERNAME).first(): print("SysAdmin exists."); return
    role = Role.query.filter_by(name="SystemAdmin", school_id=None).first() or seed_permissions_and_system_roles()
    if not role: print("SysAdmin role fail."); return
    p = Person.query.filter_by(email=DEFAULT_ADMIN_EMAIL).first()
    if not p: p = Person(first_name="Sys",last_name="Admin",email=DEFAULT_ADMIN_EMAIL); db.session.add(p); db.session.flush()
    u = User(username=DEFAULT_ADMIN_USERNAME, password_hash=generate_password_hash(DEFAULT_ADMIN_PASSWORD), person_id=p.id); db.session.add(u); db.session.flush()
    if not UserRole.query.filter_by(user_id=u.id,role_id=role.id).first(): db.session.add(UserRole(user_id=u.id,role_id=role.id))
    try:db.session.commit(); print("SysAdmin created/verified.")
    except Exception as e: db.session.rollback(); print(f"Err SysAdm: {e}")


def register_cli_commands(app):
    @app.cli.command('seed-all')
    def seed_all_cmd():
        with app.app_context():
            print("--- STARTING SEED-ALL ---")
            seed_message_templates()
            seed_permissions_and_system_roles()
            smap = seed_schools()
            if not smap: return
            pmap = seed_persons_users_memberships(smap)
            astructs = seed_academic_structures(smap)
            gscales, etypes = seed_grading_infra(smap)
            # Updated function name call below
            seed_courses_sections_enrolls_grades(smap, astructs, pmap, gscales, etypes)
            create_admin_user_if_not_exists()
            print("--- SEED-ALL COMPLETE ---")

    @app.cli.command('seed-templates')
    def seed_templates_command():
        with app.app_context(): seed_message_templates()

    @app.cli.command('seed-core-setup')
    def seed_core_setup_command():
        """Seeds essential permissions and the SystemAdmin role. Does NOT create a default admin user."""
        with app.app_context():
            seed_permissions_and_system_roles()
            # create_admin_user_if_not_exists() # Removed: Admin creation is now interactive.
            print("Core setup (permissions, roles) complete. Admin user should be created via interactive setup on first run.")

    @app.cli.command('seed-grading-infra')
    def seed_grading_infra_command():
        with app.app_context():
            s_map = seed_schools()
            if not s_map: print("School seeding failed. Aborting."); return
            seed_grade_scales_and_levels(s_map)
            seed_evaluation_types(s_map)
            print("Grading infrastructure (scales, types) seeding complete.")

# In __init__.py: from .utils import seed_data; seed_data.register_cli_commands(app)
