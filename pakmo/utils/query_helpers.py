from pakmo.models import User #, Enrollment, Course # Temporarily commented out for Phase 1 Migration
# from pakmo import db # Not strictly needed for these initial implementations
# from sqlalchemy.orm import selectinload # Not needed if Enrollment is not used

# Functions below are temporarily disabled for Phase 1 Migration.
# They need to be refactored to work with the new schema.

def get_students_with_activity_gap(min_days, course_id=None):
    """
    Retrieves students with an activity gap greater than or equal to min_days.
    Optionally filters by a specific course.
    Returns a list of User objects.
    NEEDS REFACTORING FOR NEW SCHEMA.
    """
    # if course_id:
    #     enrollments_query = Enrollment.query.options(selectinload(Enrollment.student)).filter_by(course_id=course_id)
    # else:
    #     enrollments_query = Enrollment.query.options(selectinload(Enrollment.student))
    #
    # all_relevant_enrollments = enrollments_query.all()
    # students_with_gap = set()
    # for enrollment in all_relevant_enrollments:
    #     gap = enrollment.activity_gap
    #     if gap is not None and gap >= min_days:
    #         if enrollment.student:
    #             students_with_gap.add(enrollment.student)
    # return list(students_with_gap)
    return [] # Placeholder

def get_students_by_progress(min_percentage=0.0, max_percentage=100.0, course_id=None):
    """
    Retrieves students whose course progress falls within the given range for a specific enrollment.
    Optionally filters by a specific course.
    Returns a list of User objects.
    NEEDS REFACTORING FOR NEW SCHEMA.
    """
    # if course_id:
    #     enrollments_query = Enrollment.query.options(selectinload(Enrollment.student)).filter_by(course_id=course_id)
    # else:
    #     enrollments_query = Enrollment.query.options(selectinload(Enrollment.student))
    #
    # all_relevant_enrollments = enrollments_query.all()
    # students_in_progress_range = set()
    # for enrollment in all_relevant_enrollments:
    #     progress = enrollment.progress_percentage
    #     if min_percentage <= progress <= max_percentage:
    #         if enrollment.student:
    #             students_in_progress_range.add(enrollment.student)
    # return list(students_in_progress_range)
    return [] # Placeholder

def get_completed_students(course_id):
    """
    Retrieves students who have completed a specific course.
    Returns a list of User objects.
    NEEDS REFACTORING FOR NEW SCHEMA.
    """
    # enrollments_query = Enrollment.query.options(selectinload(Enrollment.student)).filter_by(course_id=course_id)
    #
    # completed_students = set()
    # for enrollment in enrollments_query.all():
    #     if enrollment.progress_percentage == 100.0:
    #         if enrollment.student:
    #             completed_students.add(enrollment.student)
    # return list(completed_students)
    return [] # Placeholder

# Note on efficiency: (comment as requested)
# These initial implementations iterate through enrollments in Python and check the dynamic properties.
# For very large datasets, this could be inefficient. If performance becomes an issue,
# these would be candidates for optimization, possibly by trying to express parts of the
# logic in SQL using SQLAlchemy's hybrid properties/methods or more complex queries with func.
# For now, clarity and correctness using the new properties are prioritized.
# Using selectinload(Enrollment.student) is a first step to mitigate N+1 queries on student access.
# Further batching (e.g. yield_per) could be used for memory efficiency on very large enrollment tables.
