from pakmo.models import MessageTemplate
from pakmo import db
from flask import current_app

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

def register_cli_commands(app):
    @app.cli.command('seed-templates')
    def seed_templates_command():
        """Seeds the database with default message templates."""
        with app.app_context(): # Ensure we are in app context for db operations
            seed_message_templates()

# Example of how to potentially call this from flask shell:
# from pakmo.utils.seed_data import seed_message_templates
# seed_message_templates()
#
# To make it callable via `flask seed-templates`, add to your app factory in __init__.py:
# from .utils import seed_data
# seed_data.register_cli_commands(app)
