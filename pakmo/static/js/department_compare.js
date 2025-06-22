document.addEventListener('DOMContentLoaded', function() {
    const completionRateChartErrorDiv = document.getElementById('deptCompletionRateChartError');
    const avgProgressChartErrorDiv = document.getElementById('deptAvgProgressChartError');
    const tableContainer = document.getElementById('deptPerformanceTableContainer');
    const completionRateCanvas = document.getElementById('deptCompletionRateChart');
    const avgProgressCanvas = document.getElementById('deptAvgProgressChart');

    function showError(element, message) {
        if (element) {
            element.textContent = message;
            element.style.display = 'block';
        }
    }
    function hideError(element) {
        if (element) element.style.display = 'none';
    }
    function hideCanvas(canvasElement) {
        if(canvasElement) canvasElement.style.display = 'none';
    }

    if (!completionRateCanvas || !avgProgressCanvas || !tableContainer) {
        console.error('One or more required page elements (canvas or table container) not found.');
        showError(completionRateChartErrorDiv, 'Chart canvas for completion rate not found.');
        showError(avgProgressChartErrorDiv, 'Chart canvas for average progress not found.');
        if(tableContainer) tableContainer.innerHTML = '<p class="alert alert-danger">Table container not found.</p>';
        return;
    }

    tableContainer.innerHTML = '<p><em>Fetching performance summary...</em></p>';
    hideError(completionRateChartErrorDiv);
    hideError(avgProgressChartErrorDiv);

    fetch('/api/v1/departments/performance_summary')
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(responseData => {
            // console.log('Department Performance Summary Data:', responseData);

            if (!responseData || responseData.length === 0) {
                showError(completionRateChartErrorDiv, 'No department performance data available.');
                hideCanvas(completionRateCanvas);
                showError(avgProgressChartErrorDiv, 'No department performance data available.');
                hideCanvas(avgProgressCanvas);
                tableContainer.innerHTML = '<p>No department performance data available.</p>';
                return;
            }

            const departmentNames = responseData.map(d => d.department_name);
            const completionRates = responseData.map(d => d.overall_completion_rate);
            const avgProgressRates = responseData.map(d => d.average_progress_active);

            // Render Chart 1 (Completion Rate)
            if (completionRateCanvas && typeof Chart !== 'undefined' && typeof ChartHelpers !== 'undefined') {
                ChartHelpers.createBarChart(
                    'deptCompletionRateChart',
                    'Overall Completion Rate (%)',
                    departmentNames,
                    completionRates,
                    'Overall Completion Rate by Department'
                );
            } else {
                 showError(completionRateChartErrorDiv, 'Failed to render completion rate chart (Chart.js or helpers missing).');
                 hideCanvas(completionRateCanvas);
            }

            // Render Chart 2 (Average Progress)
            if (avgProgressCanvas && typeof Chart !== 'undefined' && typeof ChartHelpers !== 'undefined') {
                ChartHelpers.createBarChart(
                    'deptAvgProgressChart',
                    'Average Progress (Active) (%)',
                    departmentNames,
                    avgProgressRates,
                    'Average Progress (Active Enrollments) by Department'
                );
            } else {
                showError(avgProgressChartErrorDiv, 'Failed to render average progress chart (Chart.js or helpers missing).');
                hideCanvas(avgProgressCanvas);
            }

            // Render Summary Table
            if (tableContainer) {
                let tableHtml = `
                    <table class="table table-striped table-hover table-sm">
                        <thead>
                            <tr>
                                <th>Department Name</th>
                                <th>Total Students</th>
                                <th>Total Enrollments</th>
                                <th>Completed Enrollments</th>
                                <th>Completion Rate (%)</th>
                                <th>Avg. Progress Active (%)</th>
                            </tr>
                        </thead>
                        <tbody>`;

                responseData.forEach(dept => {
                    tableHtml += `
                        <tr>
                            <td><a href="/dashboard/department/${dept.department_id}">${dept.department_name}</a></td>
                            <td>${dept.total_students}</td>
                            <td>${dept.total_enrollments}</td>
                            <td>${dept.completed_enrollments}</td>
                            <td>${dept.overall_completion_rate.toFixed(2)}%</td>
                            <td>${dept.average_progress_active.toFixed(2)}%</td>
                        </tr>`;
                });
                tableHtml += '</tbody></table>';
                tableContainer.innerHTML = tableHtml;
            }

        })
        .catch(error => {
            console.error('Error fetching department performance summary:', error);
            showError(completionRateChartErrorDiv, `Error loading completion rate data: ${error.message}`);
            hideCanvas(completionRateCanvas);
            showError(avgProgressChartErrorDiv, `Error loading average progress data: ${error.message}`);
            hideCanvas(avgProgressCanvas);
            if (tableContainer) tableContainer.innerHTML = `<p class="alert alert-danger">Could not load department performance data: ${error.message}</p>`;
        });
});
