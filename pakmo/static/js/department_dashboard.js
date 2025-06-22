document.addEventListener('DOMContentLoaded', function() {
    if (typeof APP_DEPARTMENT_ID === 'undefined') {
        console.error('Department ID (APP_DEPARTMENT_ID) is not defined.');
        return;
    }

    const departmentId = APP_DEPARTMENT_ID;
    const totalEnrollmentsSpan = document.getElementById('deptTotalStudentEnrollments');
    const completedEnrollmentsSpan = document.getElementById('deptTotalCompletedEnrollments');
    const userListContainer = document.getElementById('deptUserListContainer');
    const courseEngagementContainer = document.getElementById('deptCourseEngagementContainer');

    // Initial loading states
    if (totalEnrollmentsSpan) totalEnrollmentsSpan.innerHTML = '<em>Fetching...</em>';
    if (completedEnrollmentsSpan) completedEnrollmentsSpan.innerHTML = '<em>Fetching...</em>';
    if (userListContainer) userListContainer.innerHTML = '<p><em>Fetching user list...</em></p>';
    if (courseEngagementContainer) courseEngagementContainer.innerHTML = '<p><em>Fetching course engagement...</em></p>';

    fetch(`/api/v1/departments/${departmentId}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            // console.log('Department Details Data:', data);

            // Populate basic stats
            if (data.department_course_statistics) {
                if (totalEnrollmentsSpan) {
                    totalEnrollmentsSpan.textContent = data.department_course_statistics.total_student_enrollments !== undefined ?
                        data.department_course_statistics.total_student_enrollments : 'N/A';
                }
                if (completedEnrollmentsSpan) {
                    completedEnrollmentsSpan.textContent = data.department_course_statistics.total_completed_enrollments_by_students !== undefined ?
                        data.department_course_statistics.total_completed_enrollments_by_students : 'N/A';
                }
            } else {
                if (totalEnrollmentsSpan) totalEnrollmentsSpan.textContent = 'N/A';
                if (completedEnrollmentsSpan) completedEnrollmentsSpan.textContent = 'N/A';
            }

            // User list and course engagement will be populated in subsequent steps
            renderUserList(data.users_in_department, userListContainer);
            renderCourseEngagementChart(data.department_course_statistics, courseEngagementContainer);

        })
        .catch(error => {
            console.error('Error fetching department details:', error);
            if (totalEnrollmentsSpan) totalEnrollmentsSpan.textContent = 'Error';
            if (completedEnrollmentsSpan) completedEnrollmentsSpan.textContent = 'Error';
            if (userListContainer) userListContainer.innerHTML = `<p class="alert alert-danger">Could not load user data: ${error.message}</p>`;
            if (courseEngagementContainer) courseEngagementContainer.innerHTML = `<p class="alert alert-danger">Could not load course engagement data: ${error.message}</p>`;
        });

    function renderUserList(users, container) {
        if (!container) return;
        if (!users || users.length === 0) {
            container.innerHTML = '<p>No users found in this department.</p>';
            return;
        }

        let tableHtml = '<table class="table table-striped table-hover table-sm"><thead><tr><th>Name</th><th>Email</th><th>Role</th></tr></thead><tbody>';
        users.forEach(user => {
            tableHtml += `
                <tr>
                    <td><a href="/dashboard/student/${user.id}">${user.full_name || 'N/A'}</a></td>
                    <td>${user.email || 'N/A'}</td>
                    <td>${user.role || 'N/A'}</td>
                </tr>`;
        });
        tableHtml += '</tbody></table>';
        container.innerHTML = tableHtml;
    }

    function renderCourseEngagementChart(stats, container) {
        if (!container) return;
        const canvas = document.getElementById('deptCourseEngagementChart');
        if (!canvas) {
            container.innerHTML = '<p>Chart canvas not found.</p>';
            return;
        }
        if (!stats || !stats.courses_engaged_with || stats.courses_engaged_with.length === 0) {
            container.innerHTML = '<p>No course engagement data available for this department\'s students.</p>';
            return;
        }

        const courseData = stats.courses_engaged_with;
        const labels = courseData.map(c => c.course_name);
        const enrolledData = courseData.map(c => c.num_students_enrolled);
        const completedData = courseData.map(c => c.num_students_completed);

        // Clear "Loading..." message from container before drawing chart
        const loadingMsg = container.querySelector('p');
        if (loadingMsg) loadingMsg.remove();


        if (typeof ChartHelpers !== 'undefined' && ChartHelpers.createBarChart) {
            // ChartHelpers.createBarChart might need modification for grouped bars.
            // For now, using direct Chart.js for grouped bar chart:
            new Chart(canvas, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [
                        {
                            label: 'Students Enrolled',
                            data: enrolledData,
                            backgroundColor: 'rgba(54, 162, 235, 0.7)', // Blue
                            borderColor: 'rgba(54, 162, 235, 1)',
                            borderWidth: 1
                        },
                        {
                            label: 'Students Completed',
                            data: completedData,
                            backgroundColor: 'rgba(75, 192, 192, 0.7)', // Green
                            borderColor: 'rgba(75, 192, 192, 1)',
                            borderWidth: 1
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                stepSize: 1 // Ensure y-axis has integer ticks if counts are always integers
                            }
                        }
                    },
                    plugins: {
                        legend: { position: 'top' },
                        title: {
                            display: true,
                            text: `Course Engagement by Students in ${document.querySelector('h1').firstChild.textContent.trim()}` // Get dept name from H1
                        }
                    }
                }
            });
        } else {
            container.innerHTML = '<p>ChartHelpers not available or createBarChart is missing. Cannot render chart.</p>';
            console.error("ChartHelpers or ChartHelpers.createBarChart is not defined.");
        }
    }
});
