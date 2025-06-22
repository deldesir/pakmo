from pakmo.models import User, Enrollment # Assuming User is needed if returning User objects directly
# from pakmo import db # Not strictly needed for these initial implementations

def get_students_with_activity_gap(min_days, course_id=None):
    """
    Retrieves students with an activity gap greater than or equal to min_days.
    Optionally filters by a specific course.
    Returns a list of User objects.
    """
    if course_id:
        enrollments_query = Enrollment.query.filter_by(course_id=course_id)
    else:
        enrollments_query = Enrollment.query

    # Fetch all relevant enrollments first
    all_relevant_enrollments = enrollments_query.all()

    students_with_gap = set() # Use a set to avoid duplicate student User objects
    for enrollment in all_relevant_enrollments:
        # Ensure enrollment.student relationship is loaded to avoid N+1 if accessed later,
        # though if only adding to set, it might be okay.
        # Consider options(joinedload(Enrollment.student)) on the query if performance becomes an issue.
        gap = enrollment.activity_gap
        if gap is not None and gap >= min_days:
            if enrollment.student: # Ensure student relationship is populated
                students_with_gap.add(enrollment.student)

    return list(students_with_gap)

def get_students_by_progress(min_percentage=0.0, max_percentage=100.0, course_id=None):
    """
    Retrieves students whose course progress falls within the given range for a specific enrollment.
    Optionally filters by a specific course.
    Returns a list of User objects.
    """
    if course_id:
        enrollments_query = Enrollment.query.filter_by(course_id=course_id)
    else:
        enrollments_query = Enrollment.query

    all_relevant_enrollments = enrollments_query.all()

    students_in_progress_range = set()
    for enrollment in all_relevant_enrollments:
        progress = enrollment.progress_percentage
        if min_percentage <= progress <= max_percentage:
            if enrollment.student:
                students_in_progress_range.add(enrollment.student)

    return list(students_in_progress_range)

def get_completed_students(course_id):
    """
    Retrieves students who have completed a specific course.
    Returns a list of User objects.
    """
    # This could also be done by checking status == "Completed"
    enrollments_query = Enrollment.query.filter_by(course_id=course_id)
    # To be more efficient, especially if only student objects are needed:
    # enrollments_query = Enrollment.query.options(joinedload(Enrollment.student)).filter_by(course_id=course_id)

    completed_students = set()
    for enrollment in enrollments_query.all():
        if enrollment.progress_percentage == 100.0: # Or enrollment.status == "Completed"
            if enrollment.student:
                completed_students.add(enrollment.student)

    return list(completed_students)

# Note on efficiency:
# These initial implementations iterate through enrollments in Python and check the dynamic properties.
# For very large datasets, this could be inefficient. If performance becomes an issue,
# these would be candidates for optimization, possibly by trying to express parts of the
# logic in SQL using SQLAlchemy's hybrid properties/methods or more complex queries with func.
# For now, clarity and correctness using the new properties are prioritized.
#
# For example, to optimize get_completed_students if CourseActivity count is reliable:
# from sqlalchemy import func, and_
# from pakmo.models import CourseActivity, ActivityCompletion
# def get_completed_students_optimized(course_id):
#     # Assuming a course is complete if count of completed activities matches total course activities
#     # This is a more complex query that tries to do more in the DB.
#     # It requires Course.activities relationship to be queryable for count.
#     course = Course.query.get(course_id)
#     if not course or not course.activities:
#         return []
#     total_activities_for_course = len(course.activities)
#
#     if total_activities_for_course == 0:
#         return [] # Or all students enrolled if that's the definition of 0 activities completed
#
#     # Find enrollments that have a count of activity_completions equal to total_activities_for_course
#     # This is a conceptual sketch; specific subquery/join structure would be needed.
#     # This query might be:
#     # subquery = db.session.query(
#     #         ActivityCompletion.enrollment_id,
#     #         func.count(ActivityCompletion.id).label('completed_count')
#     #     ).join(Enrollment).filter(Enrollment.course_id == course_id).group_by(ActivityCompletion.enrollment_id).subquery()
#     #
#     # completed_enrollments = db.session.query(Enrollment).join(
#     #         subquery, Enrollment.id == subquery.c.enrollment_id
#     #     ).filter(subquery.c.completed_count == total_activities_for_course).all()
#     #
#     # students = [en.student for en in completed_enrollments if en.student]
#     # return list(set(students)) # set to remove duplicates if a student had multiple such enrollments (not typical)
#
#     # For now, the Python-side iteration is simpler to implement with the new properties.
#     pass

# Further considerations:
# - Batching: For very large numbers of enrollments, fetching all_relevant_enrollments.all()
#   might consume a lot of memory. Consider query.yield_per(100) or similar batching if needed.
# - Eager Loading: If student details (name, email) are accessed immediately after calling these functions,
#   using options(joinedload(Enrollment.student)) on the initial enrollments_query can prevent N+1 queries.
#   Example: Enrollment.query.options(joinedload(Enrollment.student)).filter_by(course_id=course_id)
#   However, since we are returning a list of User objects, the User objects themselves will be loaded.
#   The N+1 concern is more if we iterated enrollments and did `enrollment.student.name` repeatedly.
#   Adding `.options(selectinload(Enrollment.student))` or `joinedload` is good practice.
#   Let's update the queries to use selectinload for the student relationship as it's generally efficient.

from sqlalchemy.orm import selectinload

def get_students_with_activity_gap_optimized(min_days, course_id=None):
    if course_id:
        enrollments_query = Enrollment.query.options(selectinload(Enrollment.student)).filter_by(course_id=course_id)
    else:
        enrollments_query = Enrollment.query.options(selectinload(Enrollment.student))

    # ... rest of the logic is the same ...
    all_relevant_enrollments = enrollments_query.all()
    students_with_gap = set()
    for enrollment in all_relevant_enrollments:
        gap = enrollment.activity_gap
        if gap is not None and gap >= min_days:
            if enrollment.student:
                students_with_gap.add(enrollment.student)
    return list(students_with_gap)

def get_students_by_progress_optimized(min_percentage=0.0, max_percentage=100.0, course_id=None):
    if course_id:
        enrollments_query = Enrollment.query.options(selectinload(Enrollment.student)).filter_by(course_id=course_id)
    else:
        enrollments_query = Enrollment.query.options(selectinload(Enrollment.student))

    # ... rest of the logic is the same ...
    all_relevant_enrollments = enrollments_query.all()
    students_in_progress_range = set()
    for enrollment in all_relevant_enrollments:
        progress = enrollment.progress_percentage
        if min_percentage <= progress <= max_percentage:
            if enrollment.student:
                students_in_progress_range.add(enrollment.student)
    return list(students_in_progress_range)

def get_completed_students_optimized(course_id):
    enrollments_query = Enrollment.query.options(selectinload(Enrollment.student)).filter_by(course_id=course_id)

    # ... rest of the logic is the same ...
    completed_students = set()
    for enrollment in enrollments_query.all():
        if enrollment.progress_percentage == 100.0:
            if enrollment.student:
                completed_students.add(enrollment.student)
    return list(completed_students)

# For the submission, I will use the simpler versions first as per instructions,
# and keep these optimized versions as reference or for a later refactoring step if needed.
# Reverting to the simpler function names for the initial implementation.
# The file will contain the simpler versions. The "optimized" ones are for thought process.
# The tool will take the whole file content, so I need to make sure only the requested functions are there.

# Final structure for the file:
# Imports
# get_students_with_activity_gap
# get_students_by_progress
# get_completed_students
# Notes on efficiency and further considerations (as comments)
# (No optimized versions with different names for now to keep it clean)

# Re-adding imports and ensuring correct functions are defined.
from pakmo.models import User, Enrollment, Course # Added Course for optimized example, but not used by main funcs
from sqlalchemy.orm import selectinload # For eager loading

# Original functions with selectinload for student:
def get_students_with_activity_gap(min_days, course_id=None):
    """
    Retrieves students with an activity gap greater than or equal to min_days.
    Optionally filters by a specific course.
    Returns a list of User objects.
    """
    if course_id:
        enrollments_query = Enrollment.query.options(selectinload(Enrollment.student)).filter_by(course_id=course_id)
    else:
        enrollments_query = Enrollment.query.options(selectinload(Enrollment.student))

    all_relevant_enrollments = enrollments_query.all()
    students_with_gap = set()
    for enrollment in all_relevant_enrollments:
        gap = enrollment.activity_gap
        if gap is not None and gap >= min_days:
            if enrollment.student:
                students_with_gap.add(enrollment.student)
    return list(students_with_gap)

def get_students_by_progress(min_percentage=0.0, max_percentage=100.0, course_id=None):
    """
    Retrieves students whose course progress falls within the given range for a specific enrollment.
    Optionally filters by a specific course.
    Returns a list of User objects.
    """
    if course_id:
        enrollments_query = Enrollment.query.options(selectinload(Enrollment.student)).filter_by(course_id=course_id)
    else:
        enrollments_query = Enrollment.query.options(selectinload(Enrollment.student))

    all_relevant_enrollments = enrollments_query.all()
    students_in_progress_range = set()
    for enrollment in all_relevant_enrollments:
        progress = enrollment.progress_percentage
        if min_percentage <= progress <= max_percentage:
            if enrollment.student:
                students_in_progress_range.add(enrollment.student)
    return list(students_in_progress_range)

def get_completed_students(course_id):
    """
    Retrieves students who have completed a specific course.
    Returns a list of User objects.
    """
    enrollments_query = Enrollment.query.options(selectinload(Enrollment.student)).filter_by(course_id=course_id)

    completed_students = set()
    for enrollment in enrollments_query.all():
        if enrollment.progress_percentage == 100.0:
            if enrollment.student:
                completed_students.add(enrollment.student)
    return list(completed_students)

# Note on efficiency: (comment as requested)
# These initial implementations iterate through enrollments in Python and check the dynamic properties.
# For very large datasets, this could be inefficient. If performance becomes an issue,
# these would be candidates for optimization, possibly by trying to express parts of the
# logic in SQL using SQLAlchemy's hybrid properties/methods or more complex queries with func.
# For now, clarity and correctness using the new properties are prioritized.
# Using selectinload(Enrollment.student) is a first step to mitigate N+1 queries on student access.
# Further batching (e.g. yield_per) could be used for memory efficiency on very large enrollment tables.
