from flask import current_app # For logging or accessing app config if needed

# Note: Calculation of complex fields like 'students_completed_count' or 'average_progress'
# should ideally happen in the route handler or service layer before serialization,
# or the serializer needs access to necessary data/context.
# For now, serializers will primarily handle direct model fields and simple relationships.

def serialize_department(department):
    if not department:
        return None
    return {
        'id': department.id,
        'name': department.name,
        'total_users_count': len(department.users) if department.users else 0
    }

def serialize_course_activity(activity, include_completion_stats=False, completed_by_count=None):
    if not activity:
        return None
    data = {
        'id': activity.id,
        'name': activity.name,
        'order_index': activity.order_index
    }
    if include_completion_stats:
        # This count typically comes from an aggregated query in the route
        data['completed_by_count'] = completed_by_count if completed_by_count is not None else 0
    return data

def serialize_enrollment(enrollment, detailed=True):
    if not enrollment:
        return None

    data = {
        'enrollment_id': enrollment.id,
        'course_id': enrollment.course.id if enrollment.course else None,
        'course_name': enrollment.course.name if enrollment.course else "N/A",
        'progress_percentage': round(enrollment.progress_percentage, 2),
        'status': enrollment.status,
        'last_activity_date': enrollment.last_activity_date.isoformat() if enrollment.last_activity_date else None,
        'activity_gap': enrollment.activity_gap
    }
    if detailed:
        data.update({
            'category': enrollment.course.category if enrollment.course else None,
            'enrollment_date': enrollment.enrollment_date.isoformat() if enrollment.enrollment_date else None,
            'total_activities_in_course': enrollment.total_activities,
            'completed_activities_in_course': enrollment.completed_activities_count
        })
    return data

def serialize_course(course, detailed=False, include_enrollments=False, include_activities=False,
                     # Allow passing pre-calculated aggregate data
                     students_completed_count=None, average_progress_active_enrollments=None,
                     activity_completion_counts=None): # Dict: {activity_id: count}
    if not course:
        return None

    data = {
        'id': course.id,
        'name': course.name,
        'category': course.category,
        'total_enrollments': len(course.enrollments) if course.enrollments else 0
    }
    if detailed:
        if students_completed_count is not None:
            data['students_completed_count'] = students_completed_count
        if average_progress_active_enrollments is not None:
            data['average_progress_active_enrollments'] = round(average_progress_active_enrollments, 2)
        # Add other detailed fields that are direct attributes or simple properties of Course
        # e.g. data['description'] = course.description if hasattr(course, 'description') else None

    if include_enrollments:
        # Be cautious: serializing all enrollments can be very data-heavy.
        # Usually done for a single course detail, not a list of courses.
        data['enrollments'] = [serialize_enrollment(e, detailed=False) for e in course.enrollments] if course.enrollments else []

    if include_activities:
        # Sort activities by order_index
        sorted_activities = sorted(course.activities, key=lambda act: act.order_index) if course.activities else []
        data['activities'] = [
            serialize_course_activity(
                act,
                include_completion_stats=True,
                completed_by_count=activity_completion_counts.get(act.id, 0) if activity_completion_counts else 0
            ) for act in sorted_activities
        ]
    return data

def serialize_user_summary(user):
    if not user:
        return None

    full_name = f"{user.first_name} {user.last_name if user.last_name else ''}".strip()

    return {
        'id': user.id,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'full_name': full_name,
        'email': user.email, # Consider PII implications for listing APIs
        'role': user.role,
        'department_name': user.department.name if user.department else None,
        'phone_number': user.phone_number,
        'professional_phone_number': user.professional_phone_number
    }

def serialize_user_for_action_dashboard(user):
    """
    Custom serializer for the Action Needed Dashboard.
    Includes basic user info and details of the 'relevant_enrollment' if available.
    """
    if not user:
        return None

    summary = serialize_user_summary(user) # Get basic fields

    # Initialize fields that might come from relevant_enrollment
    summary['relevant_enrollment'] = None
    summary['activity_gap'] = None # Top-level for sorting convenience if needed
    summary['progress_percentage'] = None # Top-level
    summary['last_activity_date'] = None # Top-level
    summary['status'] = None # Top-level enrollment status

    # Check for the dynamically attached relevant enrollment
    relevant_enrollment = getattr(user, 'relevant_enrollment_for_action_dashboard', None)
    if relevant_enrollment:
        serialized_enrollment = serialize_enrollment(relevant_enrollment, detailed=True) # Use detailed for more info
        summary['relevant_enrollment'] = serialized_enrollment
        # Promote key fields from relevant_enrollment to top-level for easier access/sorting by JS if needed
        summary['activity_gap'] = serialized_enrollment.get('activity_gap')
        summary['progress_percentage'] = serialized_enrollment.get('progress_percentage')
        summary['last_activity_date'] = serialized_enrollment.get('last_activity_date')
        summary['status'] = serialized_enrollment.get('status')
    elif user.enrollments: # Fallback: if no specific one, maybe provide info from the first/most relevant?
        # This logic can be refined. For now, if no single "relevant" one was flagged by the route,
        # we don't automatically pick one here, to avoid misrepresenting why a student is on the list
        # if the filtering was broad (e.g., just by department).
        # The frontend JS already has some logic for this; this serializer provides the building blocks.
        pass # Keep relevant_enrollment as None

    # Include contact history (same as user_detail)
    from pakmo.models import ContactLog
    recent_logs = ContactLog.query.filter_by(student_id=user.id).order_by(ContactLog.contact_date.desc()).limit(3).all()
    summary['contact_history'] = [serialize_contact_log_summary(log) for log in recent_logs]

    # Ensure all enrollments are available if needed by frontend, even if one is 'relevant'
    # This could be large. Consider if only relevant_enrollment is enough.
    # For now, let's match user_detail and provide all.
    sorted_enrollments = sorted(user.enrollments, key=lambda e: e.course.name if e.course else "") if user.enrollments else []
    summary['enrollments'] = [serialize_enrollment(e, detailed=False) for e in sorted_enrollments]


    return summary


def serialize_user_detail(user, course_id_filter_details=None): # course_id_filter_details seems unused now
    if not user:
        return None

    full_name = f"{user.first_name} {user.last_name if user.last_name else ''}".strip()

    # Sort enrollments by course name for consistent output
    sorted_enrollments = sorted(user.enrollments, key=lambda e: e.course.name if e.course else "") if user.enrollments else []

    data = {
        'id': user.id,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'full_name': full_name,
        'email': user.email,
        'department': user.department.name if user.department else None,
        'role': user.role,
        'phone_number': user.phone_number,
        'professional_phone_number': user.professional_phone_number,
        'enrollments': [serialize_enrollment(e, detailed=True) for e in sorted_enrollments]
    }
    # This field was from the previous list_students implementation, might not be needed for a direct student detail.
    # if course_id_filter_details:
    #    data['enrollment_specific_to_course_filter'] = course_id_filter_details

    # Add contact history
    from pakmo.models import ContactLog # Import here to avoid circularity if models import serializers
    recent_logs = ContactLog.query.filter_by(student_id=user.id).order_by(ContactLog.contact_date.desc()).limit(3).all()
    data['contact_history'] = [serialize_contact_log_summary(log) for log in recent_logs]

    return data

def serialize_contact_log_summary(log):
    if not log:
        return None

    contacted_by_name = "N/A"
    if log.contacted_by:
        contacted_by_name = f"{log.contacted_by.first_name} {log.contacted_by.last_name or ''}".strip()

    return {
        'id': log.id,
        'contact_date': log.contact_date.isoformat() if log.contact_date else None,
        'method': log.method,
        'reason': log.reason,
        'notes': log.notes, # Or a snippet log.notes[:50] + '...' if log.notes and len(log.notes) > 50 else log.notes,
        'contacted_by_name': contacted_by_name
    }

def serialize_activity_timing_stat(stat_item):
    if not stat_item: # Should not happen if list is constructed carefully
        return None
    return {
        "from_activity_id": stat_item.get("from_activity_id"),
        "from_activity_name": stat_item.get("from_activity_name"),
        "to_activity_id": stat_item.get("to_activity_id"),
        "to_activity_name": stat_item.get("to_activity_name"),
        "to_activity_order_index": stat_item.get("to_activity_order_index"),
        # Handle None for average_days if no data points
        "average_days_to_complete_step": round(stat_item.get("average_days_to_complete_step"), 2) if stat_item.get("average_days_to_complete_step") is not None else None,
        "data_points_count": stat_item.get("data_points_count", 0)
    }

def serialize_course_health_stats(course, timing_stats_list):
    if not course: # Should always be a course object
        return None
    return {
        "course_id": course.id,
        "course_name": course.name,
        "activity_timing_stats": [serialize_activity_timing_stat(item) for item in timing_stats_list if item] # Filter out None items just in case
    }

def serialize_department_performance_data(dept_summary_item):
    if not dept_summary_item:
        return None
    return {
        "department_id": dept_summary_item.get("department_id"),
        "department_name": dept_summary_item.get("department_name"),
        "total_students": dept_summary_item.get("total_students", 0),
        "total_enrollments": dept_summary_item.get("total_enrollments", 0),
        "completed_enrollments": dept_summary_item.get("completed_enrollments", 0),
        "overall_completion_rate": round(dept_summary_item.get("overall_completion_rate", 0.0), 2),
        "average_progress_active": round(dept_summary_item.get("average_progress_active", 0.0), 2)
    }

def serialize_trend_data_point(period_str, value_int):
    return {
        "period": period_str, # e.g., "YYYY-MM"
        "value": value_int
    }

def serialize_trends_response(metric_str, granularity_str, trend_data_list_of_dicts):
    return {
        "metric": metric_str,
        "granularity": granularity_str,
        "trend_data": trend_data_list_of_dicts # Assumes trend_data_list_of_dicts is already serialized
    }

def serialize_leaderboard_item(enrollment, rank):
    if not enrollment or not enrollment.student: # Ensure enrollment and student exist
        return None # Or some default error structure

    student = enrollment.student
    return {
        "rank": rank,
        "student_id": student.id,
        "student_full_name": f"{student.first_name} {student.last_name or ''}".strip(),
        "student_department_name": student.department.name if student.department else None,
        "progress_percentage": round(enrollment.progress_percentage, 2),
        "status": enrollment.status, # This uses the dynamic property from Enrollment model
        "last_activity_date": enrollment.last_activity_date.isoformat() if enrollment.last_activity_date else None
    }

def serialize_course_leaderboard_response(course, ranked_items_list):
    if not course:
        return None
    return {
        "course_id": course.id,
        "course_name": course.name,
        "leaderboard": ranked_items_list # This list already contains serialized items
    }
