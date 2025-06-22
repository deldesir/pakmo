document.addEventListener('DOMContentLoaded', function() {
    if (typeof APP_COURSE_ID === 'undefined') {
        console.error('Course ID (APP_COURSE_ID) is not defined in the template.');
        return;
    }
    if (typeof Chart === 'undefined') {
        console.error('Chart.js is not loaded. Make sure it is included before this script.');
        return;
    }
    if (typeof ChartHelpers === 'undefined') {
        console.error('ChartHelpers is not loaded. Make sure charts_helper.js is included before this script.');
        return;
    }

    const courseId = APP_COURSE_ID;
    // console.log(`Fetching data for course ID: ${courseId}`);

    // --- Fetch Basic Course Details ---
    fetch(`/api/v1/courses/${courseId}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            // console.log('Course Details Data:', data);
            document.getElementById('courseNameHeader').textContent = data.name || 'N/A'; // Update if needed, though Jinja renders it too

            const categorySpan = document.getElementById('courseCategory')?.querySelector('span');
            if (categorySpan) categorySpan.textContent = data.category || 'N/A';

            const enrollmentsSpan = document.getElementById('totalEnrollments')?.querySelector('span');
            if (enrollmentsSpan) enrollmentsSpan.textContent = data.total_enrollments !== undefined ? data.total_enrollments : 'N/A';

            const completedSpan = document.getElementById('studentsCompleted')?.querySelector('span');
            if (completedSpan) completedSpan.textContent = data.students_completed_count !== undefined ? data.students_completed_count : 'N/A';

            const progressSpan = document.getElementById('averageProgress')?.querySelector('span');
            if (progressSpan) progressSpan.textContent = data.average_progress_active_enrollments !== undefined ? data.average_progress_active_enrollments : 'N/A';
        })
        .catch(error => {
            console.error('Error fetching course details:', error);
            const mainContainer = document.querySelector('.container-fluid h1'); // Find a prominent place
            if (mainContainer) {
                const errorMsg = document.createElement('p');
                errorMsg.className = 'alert alert-danger';
                errorMsg.textContent = `Error loading course details: ${error.message}. Please try again later.`;
                mainContainer.parentNode.insertBefore(errorMsg, mainContainer.nextSibling);
            }
        });

    // --- Fetch Course Activity Summary ---
    fetch(`/api/v1/courses/${courseId}/activity_summary`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(summaryData => {
            // console.log('Activity Summary Data:', summaryData);
            const activityLabels = summaryData.map(activity => activity.name);
            const completionCounts = summaryData.map(activity => activity.completed_by_count);

            if (document.getElementById('activityCompletionChart')) {
                ChartHelpers.createBarChart(
                    'activityCompletionChart',
                    'Completions per Activity',
                    activityLabels,
                    completionCounts,
                    `Activity Completion Counts for ${document.getElementById('courseNameHeader').textContent}`
                );
            }

            // Populate summary table (optional, chart is primary)
            const tableContainer = document.getElementById('activitySummaryTableContainer');
            if (tableContainer) {
                let tableHtml = '<table class="table table-sm table-striped"><thead><tr><th>{{_("Activity Name")}}</th><th>{{_("Completions")}}</th></tr></thead><tbody>';
                if (summaryData.length > 0) {
                    summaryData.forEach(activity => {
                        tableHtml += `<tr><td>${activity.name} (ID: ${activity.id}, Order: ${activity.order_index})</td><td>${activity.completed_by_count}</td></tr>`;
                    });
                } else {
                    tableHtml += `<tr><td colspan="2">{{_("No activity data available.")}}</td></tr>`;
                }
                tableHtml += '</tbody></table>';
                tableContainer.innerHTML = tableHtml; // Note: _() won't work here as it's JS. Translations need to be passed or handled differently.
            }
        })
        .catch(error => {
            console.error('Error fetching activity summary:', error);
            const activitySection = document.getElementById('activitySummaryTableContainer');
            if (activitySection) {
                 activitySection.innerHTML = `<p class="alert alert-warning">Could not load activity summary data: ${error.message}</p>`; // Removed _() as it's JS
            }
        });

    // --- Fetch Enrolled Students Data ---
    fetch(`/api/v1/students?course_id=${courseId}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(studentsData => {
            // console.log('Enrolled Students Data:', studentsData);
            const container = document.getElementById('enrolledStudentsTableContainer');
            if (!container) {
                console.error('Student table container not found.');
                return;
            }

            if (!studentsData || studentsData.length === 0) {
                container.innerHTML = '<p>{{_("No students currently enrolled in this course.")}}</p>'; // i18n would need JS solution
                return;
            }

            let tableHtml = '<table class="table table-striped table-hover table-sm">';
            tableHtml += `<thead><tr>
                            <th>{{_("Name")}}</th>
                            <th>{{_("Progress (%)")}}</th>
                            <th>{{_("Status")}}</th>
                            <th>{{_("Phone")}}</th>
                            <th>{{_("Actions")}}</th>
                          </tr></thead><tbody>`;

            studentsData.forEach(student => {
                const enrollmentInfo = student.enrollment_specific_to_course_filter;
                const progress = enrollmentInfo && enrollmentInfo.progress_percentage !== undefined ? `${enrollmentInfo.progress_percentage}%` : 'N/A';
                const status = enrollmentInfo && enrollmentInfo.status ? enrollmentInfo.status : 'N/A';
                const studentPhoneNumber = student.phone_number; // From serialize_user_summary
                const studentFullName = student.full_name || 'N/A';
                const studentFirstName = studentFullName.split(' ')[0] || 'Student'; // Get first name for message

                let actionButtonHtml = `<button class="btn btn-sm btn-secondary" disabled title="No phone number available">WhatsApp</button>`;
                if (studentPhoneNumber) {
                    // Clean phone number: remove non-digits, spaces, +, - etc. Basic cleaning.
                    const cleanedPhoneNumber = studentPhoneNumber.replace(/[^0-9]/g, '');

                    if (cleanedPhoneNumber) {
                        const message = `Hi ${studentFirstName}, checking in on your progress for the course "${APP_COURSE_NAME}". Let me know if you need any help!`;
                        const encodedMessage = encodeURIComponent(message);
                        const whatsappUrl = `https://wa.me/${cleanedPhoneNumber}?text=${encodedMessage}`;
                        actionButtonHtml = `<a href="${whatsappUrl}" class="btn btn-sm btn-success btn-whatsapp" target="_blank" title="Send WhatsApp to ${studentFullName}">WhatsApp</a>`;
                    } else {
                         actionButtonHtml = `<button class="btn btn-sm btn-secondary" disabled title="Invalid phone number format">WhatsApp</button>`;
                    }
                }

                tableHtml += `<tr data-phone-number="${studentPhoneNumber || ''}">
                                <td><a href="/dashboard/student/${student.id}">${studentFullName}</a></td>
                                <td>${progress}</td>
                                <td>${status}</td>
                                <td>${studentPhoneNumber || 'N/A'}</td>
                                <td>${actionButtonHtml}</td>
                              </tr>`;
            });

            tableHtml += '</tbody></table>';
            container.innerHTML = tableHtml;
            // Note: _() for table headers won't work here.
            // For JS-generated content, translations need a JS-based i18n library or passing translated strings.
            // For now, using English as placeholders for headers.
            // Update actual headers if they were using _() before, replace with plain text for JS:
            const headerRow = container.querySelector('thead tr');
            if(headerRow) {
                headerRow.cells[0].textContent = "Name";
                headerRow.cells[1].textContent = "Progress (%)";
                headerRow.cells[2].textContent = "Status";
                headerRow.cells[3].textContent = "Phone";
                headerRow.cells[4].textContent = "Actions";
            }
            // Also update the "No students" message if it was using _()
            if (!studentsData || studentsData.length === 0) {
                container.innerHTML = '<p>No students currently enrolled in this course.</p>';
            }
        })
        .catch(error => {
            console.error('Error fetching enrolled students:', error);
            const container = document.getElementById('enrolledStudentsTableContainer');
            if (container) {
                container.innerHTML = `<p class="alert alert-warning">Could not load student data: ${error.message}</p>`;
            }
        });
});
