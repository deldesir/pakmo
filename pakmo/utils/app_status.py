from pakmo.models import SiteSetting
from pakmo import db

INITIAL_ADMIN_SETUP_COMPLETE_KEY = "initial_admin_setup_complete"

def is_initial_admin_setup_complete():
    """
    Checks if the initial administrator setup has been marked as complete.
    Returns True if complete, False otherwise.
    """
    # Ensure we are in an application context if this can be called outside a request
    # from flask import current_app
    # if not current_app:
    #     # Handle cases where this might be called without an app context (e.g. some CLI scripts)
    #     # This might involve creating a temporary app context or returning a default
    #     return False # Or raise an error, depending on expected usage

    setting = SiteSetting.query.filter_by(key=INITIAL_ADMIN_SETUP_COMPLETE_KEY).first()
    if setting and setting.value == "true":
        return True
    return False

def mark_initial_admin_setup_complete():
    """
    Marks the initial administrator setup as complete.
    """
    setting = SiteSetting.query.filter_by(key=INITIAL_ADMIN_SETUP_COMPLETE_KEY).first()
    if not setting:
        setting = SiteSetting(
            key=INITIAL_ADMIN_SETUP_COMPLETE_KEY,
            value="true",
            description="Indicates whether the first admin user has been created through the interactive setup."
        )
        db.session.add(setting)
    else:
        setting.value = "true"
    # Consider potential for race conditions if multiple requests try this simultaneously,
    # though unlikely for initial setup.
    db.session.commit()

def mark_initial_admin_setup_incomplete():
    """
    Marks the initial administrator setup as incomplete.
    Useful for testing or reset scenarios.
    """
    setting = SiteSetting.query.filter_by(key=INITIAL_ADMIN_SETUP_COMPLETE_KEY).first()
    if setting:
        setting.value = "false"
        db.session.commit()
    # If the setting doesn't exist, is_initial_admin_setup_complete() will return False,
    # so it's effectively marked as incomplete.
    # Optionally, explicitly create it with value "false" if consistent presence is desired.
    # else:
    #     setting = SiteSetting(key=INITIAL_ADMIN_SETUP_COMPLETE_KEY, value="false", description="...")
    #     db.session.add(setting)
    #     db.session.commit()
