from flask import jsonify, request, current_app
from . import api_bp
# Temporarily adjust imports for Phase 1 migration. Many API routes will be broken.
from pakmo.models import User, ContactLog, MessageTemplate, SiteSetting # Models that exist
# from pakmo.models import Department as GeographicDepartment # New geographic department - Not directly used by API routes yet
from pakmo.models import OrganizationalUnit # Old Department renamed, used as 'Department' in some API routes
# Models not yet implemented in Phase 1, and are causing import errors:
# from pakmo.models import Enrollment, Course, CourseActivity, ActivityCompletion

# For routes that use Department, they likely mean OrganizationalUnit now.
# For routes that use Course, Enrollment, etc., they will need to be refactored or disabled.
from pakmo.utils.query_helpers import get_students_with_activity_gap, get_students_by_progress, get_completed_students
from flask_login import login_required, current_user
from pakmo import db
from sqlalchemy import func
from . import serializers
from .serializers import (
    serialize_department_performance_data,
    serialize_trend_data_point,
    serialize_trends_response,
    serialize_leaderboard_item, # Added
    serialize_course_leaderboard_response # Added
)
from datetime import datetime, timedelta, date
from sqlalchemy.orm import joinedload, selectinload
from dateutil.relativedelta import relativedelta
# from .errors import json_error_response


# Example placeholder route
@api_bp.route('/ping', methods=['GET'])
@login_required # Example: Protect this endpoint
def ping():
    """
    A simple ping endpoint to verify API is working.
    """
    return jsonify({'message': 'pong from API v1', 'status': 'success', 'version': '1.0'})


@api_bp.route('/courses', methods=['GET'])
@login_required
def list_courses():
    courses = Course.query.order_by(Course.name).all()
    return jsonify([serializers.serialize_course(c) for c in courses])


@api_bp.route('/courses/<int:course_id>', methods=['GET'])
@login_required
def get_course_detail(course_id):
    course = Course.query.get_or_404(course_id)

    active_enrollments = [e for e in course.enrollments if e.status != "Completed" and e.status != "Inactive"]
    total_progress = sum(e.progress_percentage for e in active_enrollments if e.progress_percentage is not None)
    avg_progress = 0.0
    if active_enrollments:
        avg_progress = total_progress / len(active_enrollments)

    num_completed_students = len(get_completed_students(course_id=course.id))

    # Pass calculated aggregates to the serializer
    data = serializers.serialize_course(
        course,
        detailed=True,
        students_completed_count=num_completed_students,
        average_progress_active_enrollments=avg_progress
        # active_enrollments_count can be added to serializer or kept here if specific
    )
    # Add any extra fields not directly covered by serializer if necessary
    data['active_enrollments_count'] = len(active_enrollments)
    return jsonify(data)


@api_bp.route('/courses/<int:course_id>/activity_summary', methods=['GET'])
@login_required
def get_course_activity_summary(course_id):
    course = Course.query.get_or_404(course_id)
    activities_data = []

    enrollments_for_course = Enrollment.query.filter_by(course_id=course.id).all()
    completions_for_course = {}
    if enrollments_for_course:
        enrollment_ids = [e.id for e in enrollments_for_course]

        completion_counts_query = db.session.query(
            ActivityCompletion.activity_id,
            func.count(ActivityCompletion.id).label('completion_count') # Label the count
        ).filter(ActivityCompletion.enrollment_id.in_(enrollment_ids)) \
         .group_by(ActivityCompletion.activity_id) \
         .all()

        completions_for_course = dict(completion_counts_query)

    # Assuming course.activities are ordered by order_index (e.g., by default relationship order or an explicit order_by in model)
    # The serializer for Course can handle activities if `include_activities=True`
    # and activity_completion_counts is passed.
    return jsonify(serializers.serialize_course(
        course,
        include_activities=True,
        activity_completion_counts=completions_for_course
    ).get('activities', [])) # Return only the activities part


@api_bp.route('/students', methods=['GET'])
@login_required
def list_students():
    # Filter parameters
    course_id = request.args.get('course_id', type=int)
    department_id = request.args.get('department_id', type=int)
    status = request.args.get('status', type=str)
    min_activity_gap = request.args.get('min_activity_gap', type=int)
    progress_min = request.args.get('progress_min', type=float)
    progress_max = request.args.get('progress_max', type=float)

    # Sorting parameters
    sort_by = request.args.get('sort_by', 'last_name') # Default sort
    sort_order = request.args.get('sort_order', 'asc') # Default order

    # Base query for students, preloading necessary relationships for filtering and serialization
    query = User.query.filter(User.role.ilike('%Student%')).options(
        selectinload(User.enrollments).selectinload(Enrollment.course),
        selectinload(User.enrollments).selectinload(Enrollment.activity_completions),
        selectinload(User.department)
        # Removed selectinload(User.contact_logs_received) due to lazy='dynamic' incompatibility
    )

    # --- Filtering Logic ---
    # Department filter (on User.department_id)
    if department_id:
        query = query.filter(User.department_id == department_id)

    # Filters that require inspecting enrollments
    if course_id or status or progress_min is not None or progress_max is not None or min_activity_gap is not None:
        query = query.join(User.enrollments) # Join to Enrollment table

        if course_id:
            query = query.filter(Enrollment.course_id == course_id)

        # The following filters (status, progress, activity_gap) depend on Enrollment properties.
        # These properties might do calculations or further queries.
        # Efficient filtering would require these to be actual columns or more complex subqueries.
        # For this implementation, we'll fetch users based on joinable criteria first,
        # then filter in Python if properties are too complex for direct SQL.
        # However, let's try to construct direct SQL filters where possible.

        # Status Filter: Enrollment.status is a property.
        # If Enrollment.status logic is simple (e.g., based on a 'status' column), it's easy.
        # If complex, this might be slow. For now, assume we might need to filter post-query for status.
        # Let's assume 'status' is a filterable column for now or a simple case expression.
        # Placeholder: If Enrollment had a `status_column`, it would be:
        # if status:
        #     query = query.filter(Enrollment.status_column == status) # Fictional direct column

        # Progress Filter: Enrollment.progress_percentage is a property.
        # Placeholder: If Enrollment had a `progress_column`, it would be:
        # if progress_min is not None:
        #     query = query.filter(Enrollment.progress_column >= progress_min)
        # if progress_max is not None:
        #     query = query.filter(Enrollment.progress_column <= progress_max)

        # Activity Gap Filter: Enrollment.activity_gap is a property.
        # Placeholder: if Enrollment had `last_activity_date_column`
        # if min_activity_gap is not None:
        #     gap_date = datetime.utcnow().date() - timedelta(days=min_activity_gap)
        #     query = query.filter(Enrollment.last_activity_date_column <= gap_date)

    # Due to the complexity of filtering by properties (status, progress, activity_gap)
    # which are calculated in Python, a common approach for moderate datasets is to
    # fetch a broader set of users based on joinable criteria (course, department)
    # and then perform the final filtering in Python. This is less efficient for large datasets.
    # For a more robust solution, these properties would need to be queryable via SQL.

    # Execute query to get potentially relevant students
    candidate_students = query.distinct().all() # distinct() because of join with enrollments
    current_app.logger.info(f"Candidate students from SQL: {len(candidate_students)}")

    # Python-side filtering for property-based criteria
    filtered_students = []
    for student in candidate_students:
        current_app.logger.debug(f"Processing student ID: {student.id} for Python-side filters.")
        matches_all_criteria = True
        relevant_enrollment_for_student = None

        if course_id or status or progress_min is not None or progress_max is not None or min_activity_gap is not None:
            found_matching_enrollment = False
            for enrollment in student.enrollments:
                try:
                    if course_id and enrollment.course_id != course_id:
                        continue

                    enroll_status = enrollment.status
                    if status and enroll_status != status:
                        continue

                    current_progress = enrollment.progress_percentage
                    if progress_min is not None and (current_progress is None or current_progress < progress_min):
                        continue
                    if progress_max is not None and (current_progress is None or current_progress > progress_max):
                        continue

                    current_gap = enrollment.activity_gap
                    if min_activity_gap is not None and (current_gap is None or current_gap < min_activity_gap):
                        continue

                    found_matching_enrollment = True
                    relevant_enrollment_for_student = enrollment
                    break
                except Exception as e:
                    current_app.logger.error(f"Error accessing properties for enrollment ID {enrollment.id} of student ID {student.id}: {e}", exc_info=True)
                    # Depending on strictness, you might choose to skip this enrollment or student
                    # For now, this error means this enrollment does not match.
                    continue

            if not found_matching_enrollment:
                matches_all_criteria = False

        if matches_all_criteria:
            # If specific enrollment filters were active and found a match, relevant_enrollment_for_student is set.
            # If no enrollment filters were active, relevant_enrollment_for_student is None.
            # If enrollment filters were active but none matched (and this led to matches_all_criteria = False), this block isn't hit.

            chosen_enrollment_for_dashboard = relevant_enrollment_for_student

            # If no specific enrollment was pinpointed by filters (either no enrollment filters,
            # or student met other criteria despite no enrollment matching specific enrollment filters),
            # AND the student has enrollments, we should pick one to be "relevant" for display.
            if not chosen_enrollment_for_dashboard and student.enrollments:
                current_app.logger.debug(f"Student ID: {student.id} had no filter-specific relevant_enrollment. Selecting a default one.")
                # Strategy: Prioritize non-completed, then sort by actionability.
                actionable_enrollments = [e for e in student.enrollments if e.status != "Completed"]

                if actionable_enrollments:
                    # Refined Sort: Prioritize "In Progress", then "Inactive", then "Just Started"
                    # Within each, sort by activity_gap (desc), then progress (asc)
                    status_priority = {"In Progress": 1, "Inactive": 2, "Just Started": 3}
                    actionable_enrollments.sort(key=lambda e: (
                        status_priority.get(e.status, 99), # Status: In Progress > Inactive > Just Started
                        -(e.activity_gap if e.activity_gap is not None else -1), # Higher gap first
                        (e.progress_percentage if e.progress_percentage is not None else 101)
                    ))
                    chosen_enrollment_for_dashboard = actionable_enrollments[0]
                    current_app.logger.debug(f"Student ID: {student.id} - selected actionable enrollment ID: {chosen_enrollment_for_dashboard.id} (Status: {chosen_enrollment_for_dashboard.status}, Gap: {chosen_enrollment_for_dashboard.activity_gap}, Progress: {chosen_enrollment_for_dashboard.progress_percentage})")
                elif student.enrollments: # If all are completed, or no specific actionable ones, just pick first overall.
                    chosen_enrollment_for_dashboard = student.enrollments[0]
                    current_app.logger.debug(f"Student ID: {student.id} - all enrollments seem completed or non-actionable. Selected first enrollment ID: {chosen_enrollment_for_dashboard.id}")

            student.relevant_enrollment_for_action_dashboard = chosen_enrollment_for_dashboard
            filtered_students.append(student)
        else:
            current_app.logger.debug(f"Student ID: {student.id} filtered out by Python-side criteria.")

    current_app.logger.info(f"Students after Python filtering: {len(filtered_students)}")
    # --- Sorting Logic ---
    current_app.logger.debug(f"Sorting {len(filtered_students)} students by '{sort_by}' order '{sort_order}'.")
    reverse_sort = sort_order == 'desc'

    # Define sort key functions for clarity and safety with None values
    def get_activity_gap_key(student):
        enrollment = getattr(student, 'relevant_enrollment_for_action_dashboard', None)
        if enrollment and enrollment.activity_gap is not None:
            return enrollment.activity_gap
        return float('inf') if not reverse_sort else float('-inf')

    def get_progress_key(student):
        enrollment = getattr(student, 'relevant_enrollment_for_action_dashboard', None)
        if enrollment and enrollment.progress_percentage is not None:
            return enrollment.progress_percentage
        return float('-inf') if not reverse_sort else float('inf')

    def get_last_activity_date_key(student):
        enrollment = getattr(student, 'relevant_enrollment_for_action_dashboard', None)
        if enrollment and enrollment.last_activity_date is not None:
            return enrollment.last_activity_date
        return date.min if not reverse_sort else date.max

    try:
        if sort_by == 'first_name':
            filtered_students.sort(key=lambda s: (s.first_name or "").lower(), reverse=reverse_sort)
        elif sort_by == 'last_name':
            filtered_students.sort(key=lambda s: (s.last_name or "").lower(), reverse=reverse_sort)
        elif sort_by == 'activity_gap':
            filtered_students.sort(key=get_activity_gap_key, reverse=reverse_sort)
        elif sort_by == 'progress_percentage':
            filtered_students.sort(key=get_progress_key, reverse=reverse_sort)
        elif sort_by == 'last_activity_date':
            filtered_students.sort(key=get_last_activity_date_key, reverse=reverse_sort)
    except Exception as e:
        current_app.logger.error(f"Error during sorting: {e}", exc_info=True)
        # Potentially return error or unsorted list if sorting fails critically
        # For now, if sort fails, it might proceed with partially sorted or unsorted if error is per-item

    current_app.logger.debug("Serialization started.")
    try:
        students_data = [serializers.serialize_user_for_action_dashboard(s) for s in filtered_students]
    except Exception as e:
        current_app.logger.error(f"Error during serialization: {e}", exc_info=True)
        return jsonify({"error": "Internal server error during data serialization."}), 500

    current_app.logger.info(f"Successfully prepared {len(students_data)} students for JSON response.")
    return jsonify(students_data)


@api_bp.route('/students/<int:student_id>', methods=['GET'])
@login_required
def get_student_detail(student_id):
    student = User.query.filter_by(id=student_id).filter(User.role.ilike('%Student%')).first_or_404(description="Student not found or user is not a student.")
    return jsonify(serializers.serialize_user_detail(student))


# Department Endpoints
@api_bp.route('/departments', methods=['GET'])
@login_required
def list_departments():
    departments = Department.query.order_by(Department.name).all()
    return jsonify([serializers.serialize_department(d) for d in departments])

@api_bp.route('/departments/<int:department_id>', methods=['GET'])
@login_required
def get_department_detail(department_id):
    department = Department.query.get_or_404(department_id)

    # Serialize basic department info
    department_data = serializers.serialize_department(department) # total_users_count is included

    # Prepare user list
    # Order users by first_name, then last_name for consistent output
    sorted_users = sorted(department.users, key=lambda u: (u.first_name.lower(), (u.last_name or '').lower()))
    department_data['users_in_department'] = [serializers.serialize_user_summary(u) for u in sorted_users]

    # Aggregated course statistics for 'Student' users in this department
    student_users_in_dept = [user for user in department.users if 'Student' in user.role]
    total_student_enrollments = 0
    total_completed_enrollments_by_students = 0
    course_engagement_map = {}

    for student_user in student_users_in_dept:
        for enrollment in student_user.enrollments:
            if not enrollment.course: continue
            total_student_enrollments += 1
            if enrollment.status == "Completed":
                total_completed_enrollments_by_students += 1

            course_id = enrollment.course_id
            if course_id not in course_engagement_map:
                course_engagement_map[course_id] = {
                    'name': enrollment.course.name,
                    'enrolled_count': 0,
                    'completed_count': 0
                }
            course_engagement_map[course_id]['enrolled_count'] += 1
            if enrollment.status == "Completed":
                course_engagement_map[course_id]['completed_count'] += 1

    courses_engaged_data = [
        {'course_id': cid, 'course_name': cdata['name'],
         'num_students_enrolled': cdata['enrolled_count'],
         'num_students_completed': cdata['completed_count']}
        for cid, cdata in sorted(course_engagement_map.items(), key=lambda item: item[1]['name'])
    ]

    department_data['department_course_statistics'] = {
        'total_student_enrollments': total_student_enrollments,
        'total_completed_enrollments_by_students': total_completed_enrollments_by_students,
        'courses_engaged_with': courses_engaged_data
    }
    return jsonify(department_data)


def get_month_range(start_date, end_date):
    months = []
    current_date = start_date
    while current_date <= end_date:
        months.append(current_date.strftime('%Y-%m'))
        # Move to the first day of the next month
        # Add one month
        current_date += relativedelta(months=1)
        # Ensure it's the first of that month (handles varying month lengths)
        current_date = current_date.replace(day=1)
    return months

@api_bp.route('/trends', methods=['GET'])
@login_required
def get_trends_data():
    metric = request.args.get('metric')
    granularity = request.args.get('granularity', 'monthly')
    try:
        months_range_str = request.args.get('months_range', '12') # Get as string first
        months_range = int(months_range_str)
    except ValueError:
        return jsonify({'error': 'Bad Request', 'message': 'months_range must be an integer'}), 400

    if not metric or metric not in ['enrollments', 'completions']:
        return jsonify({'error': 'Bad Request', 'message': 'Missing or invalid metric parameter (must be "enrollments" or "completions")'}), 400
    if granularity != 'monthly':
        return jsonify({'error': 'Bad Request', 'message': 'Granularity currently only supports "monthly"'}), 400
    if months_range <= 0 or months_range > 60: # Added upper limit for sanity
        return jsonify({'error': 'Bad Request', 'message': 'months_range must be positive and not excessively large (e.g., 1-60)'}), 400

    today = date.today()
    # Ensure end_date_for_range is the last day of the month for "up to current date" for completions
    # or for enrollments, it could be today.
    # For period generation, we want to include the current month.
    # So, if today is Jun 22, 2025, the last period is "2025-06".
    end_period_month = today.replace(day=1) # First day of current month
    start_period_month = end_period_month - relativedelta(months=months_range - 1)

    all_periods_in_range = get_month_range(start_period_month, end_period_month)
    results_dict = {period: 0 for period in all_periods_in_range}

    if metric == 'enrollments':
        # Query enrollments that occurred up to the end of the current day
        query_end_date = today
        query_start_date = start_period_month

        query = db.session.query(
            func.strftime('%Y-%m', Enrollment.enrollment_date).label('period'),
            func.count(Enrollment.id).label('value')
        ).filter(
            Enrollment.enrollment_date >= query_start_date,
            Enrollment.enrollment_date <= query_end_date
        ).group_by('period').all()

        for row in query:
            if row.period in results_dict:
                results_dict[row.period] = row.value

    elif metric == 'completions':
        # For completions, we consider them "completed in a month" if their last_activity_date falls in that month.
        # The Enrollment.status == "Completed" and Enrollment.last_activity_date are key.
        # Query enrollments that are completed and whose last_activity_date falls within our overall range.

        # Define the absolute start and end dates for the database query
        # Start of the first month in range
        query_start_date_completions = start_period_month
        # End of the current month (last day of the month that 'today' is in)
        query_end_date_completions = (end_period_month + relativedelta(months=1)) - relativedelta(days=1)


        # This is tricky with properties. A direct SQL approach on a date column is easier.
        # Since last_activity_date is a property, we might need to fetch more and filter in Python,
        # or have a raw `completion_timestamp` column on Enrollment if this becomes a performance issue.
        # The current Enrollment.last_activity_date property returns a DATE object.

        # Fetch all enrollments that *could* have been completed in the broad range
        # This is not ideal, but simpler with the current property.
        # A better way would be to have a direct SQL-filterable completion_date on Enrollment.
        # For now, let's try to filter as much as possible.

        # Potential issue: If last_activity_date is derived from ActivityCompletion.completion_date (which is DateTime),
        # we need to ensure the property access doesn't cause N+1.
        # The property itself iterates `self.activity_completions`.
        # Let's assume `selectinload(Enrollment.activity_completions)` would be needed on any Enrollment query
        # if we were to iterate and access `.last_activity_date` or `.status` many times.

        # For the sake of getting a working V1 of this endpoint with current properties:
        enrollments_in_potential_range = Enrollment.query.options(
            selectinload(Enrollment.activity_completions) # For .last_activity_date and .status
        ).filter(
            # Crude filter: enrollments that started before the end of our range
            # and are completed. More precise filtering by last_activity_date in Python.
            Enrollment.enrollment_date <= query_end_date_completions
        ).all()

        for enrollment in enrollments_in_potential_range:
            if enrollment.status == "Completed":
                comp_date = enrollment.last_activity_date # This is a date object
                if comp_date and query_start_date_completions <= comp_date <= query_end_date_completions:
                    period_str = comp_date.strftime('%Y-%m')
                    if period_str in results_dict:
                        results_dict[period_str] += 1

    trend_data_final = [serializers.serialize_trend_data_point(p, v) for p,v in sorted(results_dict.items())]

    return jsonify(serializers.serialize_trends_response(metric, granularity, trend_data_final))


@api_bp.route('/courses/<int:course_id>/leaderboard', methods=['GET'])
@login_required
def get_course_leaderboard(course_id):
    try:
        limit = int(request.args.get('limit', 10))
    except ValueError:
        limit = 10 # Default if limit is not a valid integer
    if limit <= 0 or limit > 100: # Added upper bound for sanity
        limit = 10

    course = Course.query.get_or_404(course_id)

    # Fetch enrollments, preloading student and student's department.
    # Also preload activity_completions for Enrollment properties (status, progress, last_activity_date).
    enrollments_query = Enrollment.query.options(
        selectinload(Enrollment.student).selectinload(User.department),
        selectinload(Enrollment.activity_completions) # For Enrollment properties
    ).filter_by(course_id=course.id)

    # Apply a basic filter to exclude users who shouldn't be on a leaderboard,
    # e.g., if their status is 'Inactive' or they have 0 progress and are old enrollments.
    # This depends on how "active participation" for leaderboard is defined.
    # For now, we sort all, but this could be a point of optimization.
    # enrollments_query = enrollments_query.filter(Enrollment.status != "Inactive") # Example filter

    all_enrollments_for_course = enrollments_query.all()

    def sort_key(enrollment):
        # For last_activity_date (descending sort): None means least active, should come last.
        # So, if None, use a very early date (min ordinal), which becomes a large negative, pushing it down.
        last_active_ordinal = date.min.toordinal()
        if enrollment.last_activity_date:
            last_active_ordinal = enrollment.last_activity_date.toordinal()

        # For enrollment_date (ascending sort): None means unknown, could be last.
        # So, if None, use a very late date (max ordinal).
        enrollment_date_ordinal = date.max.toordinal()
        if enrollment.enrollment_date:
            enrollment_date_ordinal = enrollment.enrollment_date.toordinal()

        return (
            -enrollment.progress_percentage,  # Primary: progress (desc)
            -last_active_ordinal,             # Secondary: last activity date (desc)
            enrollment_date_ordinal           # Tertiary: enrollment_date (asc)
        )

    sorted_enrollments = sorted(all_enrollments_for_course, key=sort_key)

    top_enrollments = sorted_enrollments[:limit]

    leaderboard_data = []
    for i, enrollment in enumerate(top_enrollments):
        # Ensure student object is loaded; selectinload should handle this.
        if enrollment.student: # Should always be true due to how enrollments are created
            leaderboard_data.append(serializers.serialize_leaderboard_item(enrollment, rank=i + 1))
        else:
            # Log if an enrollment surprisingly has no student.
            current_app.logger.warning(f"Enrollment ID {enrollment.id} found with no associated student for leaderboard.")

    return jsonify(serializers.serialize_course_leaderboard_response(course, leaderboard_data))


@api_bp.route('/departments/performance_summary', methods=['GET'])
@login_required
def get_departments_performance_summary():
    # Eager load users, their enrollments, and the course for each enrollment.
    # Also eager load the enrollment's activity_completions to accurately use Enrollment.status and Enrollment.progress_percentage
    departments = Department.query.options(
        selectinload(Department.users).selectinload(User.enrollments).selectinload(Enrollment.course),
        selectinload(Department.users).selectinload(User.enrollments).selectinload(Enrollment.activity_completions)
    ).order_by(Department.name).all()

    summary_data = []
    for dept in departments:
        student_users = [user for user in dept.users if 'Student' in user.role]

        if not student_users:
            # Still include department in summary, but with zero student-related stats
            summary_data.append({
                "department_id": dept.id,
                "department_name": dept.name,
                "total_students": 0,
                "total_enrollments": 0,
                "completed_enrollments": 0,
                "overall_completion_rate": 0.0,
                "average_progress_active": 0.0
            })
            continue

        dept_total_enrollments = 0
        dept_completed_enrollments = 0
        active_enrollments_progress_sum = 0.0
        active_enrollments_count = 0

        for student in student_users:
            for enrollment in student.enrollments: # These are now preloaded
                dept_total_enrollments += 1
                # The Enrollment.status and .progress_percentage properties will use the preloaded activity_completions
                if enrollment.status == "Completed":
                    dept_completed_enrollments += 1
                # Consider "Inactive" as not active for average progress calculation
                elif enrollment.status != "Inactive": # "In Progress" or "Just Started"
                    active_enrollments_progress_sum += enrollment.progress_percentage
                    active_enrollments_count += 1

        overall_completion_rate = 0.0
        if dept_total_enrollments > 0:
            overall_completion_rate = (dept_completed_enrollments / dept_total_enrollments) * 100

        average_progress_active = 0.0
        if active_enrollments_count > 0:
            average_progress_active = active_enrollments_progress_sum / active_enrollments_count

        summary_data.append({
            "department_id": dept.id,
            "department_name": dept.name,
            "total_students": len(student_users),
            "total_enrollments": dept_total_enrollments,
            "completed_enrollments": dept_completed_enrollments,
            "overall_completion_rate": overall_completion_rate,
            "average_progress_active": average_progress_active
        })

    return jsonify([serialize_department_performance_data(item) for item in summary_data])


@api_bp.route('/message_templates/<string:template_name>', methods=['GET'])
@login_required # Or broader access if templates are public, but likely admin/staff use
def get_message_template_by_name(template_name):
    """
    Fetches a message template by its unique name.
    """
    template = MessageTemplate.query.filter_by(name=template_name).first()
    if not template:
        return jsonify({'error': 'Not Found', 'message': f'Message template "{template_name}" not found.'}), 404

    return jsonify({
        'name': template.name,
        'template_text': template.template_text,
        'description': template.description
    })

@api_bp.route('/settings/<string:setting_key>', methods=['GET'])
@login_required # Consider if some settings might be public; for now, protected
def get_site_setting(setting_key):
    """
    Fetches a specific site setting by its key.
    Returns the setting's value.
    """
    setting = SiteSetting.query.filter_by(key=setting_key).first()
    if not setting:
        # Return a specific structure or just 404 if a setting not being found means "use default"
        # For template names, if a setting is not found, JS will use its hardcoded default.
        # So, returning 404 is acceptable.
        return jsonify({'error': 'Not Found', 'message': f'Setting with key "{setting_key}" not found.'}), 404

    return jsonify({
        'key': setting.key,
        'value': setting.value
        # Not returning description or other fields unless needed by client
    })

@api_bp.route('/contact_logs', methods=['POST'])
@login_required
def create_contact_log():
    data = request.get_json()
    if not data or not data.get('student_id'):
        # Assuming json_error_response is available via api_bp.errorhandler or app_errorhandler
        # For direct use: from .errors import json_error_response
        # return json_error_response(400, 'Missing student_id')
        return jsonify({'error': 'Bad Request', 'message': 'Missing student_id'}), 400

    student_id = data.get('student_id')
    course_id = data.get('course_id') # Optional
    method = data.get('method')       # Optional
    reason = data.get('reason')       # Optional
    notes = data.get('notes')         # Optional

    # Verify student exists
    student_user = User.query.get(student_id)
    if not student_user:
         return jsonify({'error': 'Not Found', 'message': 'Student not found'}), 404

    # Verify course exists if course_id is provided
    if course_id:
        course_obj = Course.query.get(course_id)
        if not course_obj:
            return jsonify({'error': 'Not Found', 'message': 'Course not found'}), 404

    new_log = ContactLog(
        student_id=student_id,
        contacted_by_id=current_user.id, # Assumes admin/teacher is logged in
        course_id=course_id,
        method=method,
        reason=reason,
        notes=notes
        # contact_date defaults to datetime.utcnow via model's default
    )
    db.session.add(new_log)
    db.session.commit()

    # Basic serialization for response
    log_data = {
        'id': new_log.id,
        'student_id': new_log.student_id,
        'contacted_by_id': new_log.contacted_by_id,
        'course_id': new_log.course_id,
        'contact_date': new_log.contact_date.isoformat(),
        'method': new_log.method,
        'reason': new_log.reason,
        'notes': new_log.notes
    }
    return jsonify({'message': 'Contact log created successfully', 'log': log_data}), 201


@api_bp.route('/courses/<int:course_id>/activity_timing_stats', methods=['GET'])
@login_required
def get_course_activity_timing_stats(course_id):
    # Eager load necessary data to minimize queries in loops
    # Load course with its activities (ordered by order_index is ideal if relationship is set up that way)
    # and its enrollments, each enrollment's activity_completions, and each completion's specific activity object.
    course = Course.query.options(
        selectinload(Course.activities),
        selectinload(Course.enrollments).selectinload(Enrollment.activity_completions).joinedload(ActivityCompletion.activity)
    ).get_or_404(course_id)

    if not course.activities:
        return jsonify(serializers.serialize_course_health_stats(course, []))

    # Ensure activities are sorted by order_index for correct sequential processing
    # The relationship on Course model should ideally have `order_by=CourseActivity.order_index`
    # If not, sort them explicitly here.
    sorted_activities = sorted(course.activities, key=lambda act: act.order_index)

    activity_timing_stats_result = []

    # Iterate through activities starting from the second one to form pairs
    for i in range(1, len(sorted_activities)):
        prev_activity = sorted_activities[i-1]
        current_activity = sorted_activities[i]

        time_diffs_for_step = [] # List of timedelta objects for this specific step (prev_activity -> current_activity)

        for enrollment in course.enrollments:
            # Create a map of activity_id to completion_date for this student's completions for quick lookup
            student_completions = {comp.activity_id: comp.completion_date
                                   for comp in enrollment.activity_completions}

            prev_activity_completion_date = student_completions.get(prev_activity.id)
            current_activity_completion_date = student_completions.get(current_activity.id)

            if prev_activity_completion_date and current_activity_completion_date:
                # Ensure dates are actual datetime objects (they should be from SQLAlchemy)
                if isinstance(prev_activity_completion_date, datetime) and \
                   isinstance(current_activity_completion_date, datetime):
                    if current_activity_completion_date > prev_activity_completion_date: # Sanity check
                        time_diffs_for_step.append(current_activity_completion_date - prev_activity_completion_date)
                # If dates are just date objects (not datetime), handle appropriately or ensure model consistency
                # For this example, assuming DateTime fields in model.

        avg_time_delta_seconds = None
        if time_diffs_for_step:
            total_time_delta = sum(time_diffs_for_step, timedelta()) # Sum of timedeltas
            avg_time_delta_seconds = total_time_delta.total_seconds() / len(time_diffs_for_step)

        average_days = avg_time_delta_seconds / (24 * 60 * 60) if avg_time_delta_seconds is not None else None

        activity_timing_stats_result.append({
            "from_activity_id": prev_activity.id,
            "from_activity_name": prev_activity.name,
            "to_activity_id": current_activity.id,
            "to_activity_name": current_activity.name,
            "to_activity_order_index": current_activity.order_index, # Useful for sorting/display on frontend
            "average_days_to_complete_step": average_days,
            "data_points_count": len(time_diffs_for_step)
        })

    return jsonify(serializers.serialize_course_health_stats(course, activity_timing_stats_result))
