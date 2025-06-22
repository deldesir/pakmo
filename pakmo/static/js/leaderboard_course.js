document.addEventListener('DOMContentLoaded', function() {
    const courseId = typeof APP_COURSE_ID !== 'undefined' ? APP_COURSE_ID : null;
    // const courseName = typeof APP_COURSE_NAME !== 'undefined' ? APP_COURSE_NAME : 'Course'; // For titles if needed
    const leaderboardContainer = document.getElementById('leaderboardTableContainer');
    // const limitSelector = document.getElementById('leaderboardLimitSelector'); // For optional limit control

    if (!courseId) {
        console.error('Course ID (APP_COURSE_ID) is not defined.');
        if (leaderboardContainer) leaderboardContainer.innerHTML = '<p class="alert alert-danger">Configuration error: Course ID missing.</p>';
        return;
    }
    if (!leaderboardContainer) {
        console.error('leaderboardTableContainer not found.');
        return;
    }

    function fetchLeaderboardData(limit = 10) {
        leaderboardContainer.innerHTML = `<p><em>Fetching leaderboard (top ${limit})...</em></p>`;

        fetch(`/api/v1/courses/${courseId}/leaderboard?limit=${limit}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .then(responseData => {
                // console.log('Leaderboard Data:', responseData);
                if (!responseData.leaderboard || responseData.leaderboard.length === 0) {
                    leaderboardContainer.innerHTML = '<p>Leaderboard data is not available or no students qualify.</p>';
                    return;
                }

                let tableHtml = `
                    <table class="table table-striped table-hover table-sm">
                        <thead>
                            <tr>
                                <th>Rank</th>
                                <th>Student Name</th>
                                <th>Department</th>
                                <th>Progress (%)</th>
                                <th>Status</th>
                                <th>Last Activity</th>
                            </tr>
                        </thead>
                        <tbody>`;

                responseData.leaderboard.forEach(item => {
                    const studentLink = `<a href="/dashboard/student/${item.student_id}">${item.student_full_name}</a>`;
                    const departmentName = item.student_department_name || 'N/A';
                    const progress = item.progress_percentage !== null ? item.progress_percentage.toFixed(2) + '%' : 'N/A';
                    const status = item.status || 'N/A';
                    const lastActivity = item.last_activity_date ? new Date(item.last_activity_date).toLocaleDateString() : 'N/A';

                    tableHtml += `
                        <tr>
                            <td>${item.rank}</td>
                            <td>${studentLink}</td>
                            <td>${departmentName}</td>
                            <td>${progress}</td>
                            <td>${status}</td>
                            <td>${lastActivity}</td>
                        </tr>`;
                });
                tableHtml += '</tbody></table>';
                leaderboardContainer.innerHTML = tableHtml;
            })
            .catch(error => {
                console.error('Error fetching leaderboard data:', error);
                leaderboardContainer.innerHTML = `<p class="alert alert-danger">Could not load leaderboard data: ${error.message}</p>`;
            });
    }

    // Initial call
    fetchLeaderboardData();

    // Optional: Event listener for limit selector
    // if (limitSelector) {
    //     limitSelector.addEventListener('change', function() {
    //         fetchLeaderboardData(parseInt(this.value, 10));
    //     });
    // }
});
