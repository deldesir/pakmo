document.addEventListener('DOMContentLoaded', function() {
    if (typeof APP_COURSE_ID === 'undefined' || typeof APP_COURSE_NAME === 'undefined') {
        console.error('Course ID or Course Name is not defined in the template.');
        const chartErrorDiv = document.getElementById('activityLagTimeChartError');
        if(chartErrorDiv) chartErrorDiv.textContent = 'Configuration error: Course ID or Name missing.';
        if(chartErrorDiv) chartErrorDiv.style.display = 'block';
        return;
    }
    if (typeof Chart === 'undefined') {
        console.error('Chart.js is not loaded.');
        const chartErrorDiv = document.getElementById('activityLagTimeChartError');
        if(chartErrorDiv) chartErrorDiv.textContent = 'Error: Chart.js library not loaded.';
        if(chartErrorDiv) chartErrorDiv.style.display = 'block';
        return;
    }
     if (typeof ChartHelpers === 'undefined') {
        console.error('ChartHelpers is not loaded.');
        // We might not use ChartHelpers if we define the chart directly here for more customization.
    }

    const courseId = APP_COURSE_ID;
    const courseName = APP_COURSE_NAME;
    const chartErrorDiv = document.getElementById('activityLagTimeChartError');
    const canvasElement = document.getElementById('activityLagTimeChart');

    if (!canvasElement) {
        console.error('Canvas element activityLagTimeChart not found.');
        if(chartErrorDiv) chartErrorDiv.textContent = 'Error: Chart canvas element not found.';
        if(chartErrorDiv) chartErrorDiv.style.display = 'block';
        return;
    }
    const ctx = canvasElement.getContext('2d');

    fetch(`/api/v1/courses/${courseId}/activity_timing_stats`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(responseData => {
            // console.log('Activity Timing Stats Data:', responseData);
            const stats = responseData.activity_timing_stats;

            if (!stats || stats.length === 0) {
                if(chartErrorDiv) chartErrorDiv.textContent = 'No activity timing data available for this course.';
                if(chartErrorDiv) chartErrorDiv.style.display = 'block';
                canvasElement.style.display = 'none'; // Hide canvas if no data
                return;
            }

            const labels = stats.map(item => `${item.from_activity_name} \u2192 ${item.to_activity_name}`); // Unicode right arrow
            const dataValues = stats.map(item => item.average_days_to_complete_step);
            const dataPointsCounts = stats.map(item => item.data_points_count);

            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Average Days Between Activities',
                        data: dataValues,
                        backgroundColor: ChartHelpers.getRandomColors(dataValues.length), // Use helper for variety
                        borderColor: ChartHelpers.getRandomColors(dataValues.length), // Or single color
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    indexAxis: 'y', // Horizontal bar chart for better readability of long labels
                    scales: {
                        x: { // Was y, now x for horizontal bar
                            beginAtZero: true,
                            title: {
                                display: true,
                                text: 'Average Days'
                            }
                        },
                        y: { // Was x, now y for horizontal bar
                            title: {
                                display: true,
                                text: 'Activity Step Transition'
                            }
                        }
                    },
                    plugins: {
                        legend: {
                            display: true, // Or false if only one dataset
                            position: 'top',
                        },
                        title: {
                            display: true,
                            text: `Average Lag Time Between Activities for ${courseName}`
                        },
                        tooltip: {
                            callbacks: {
                                label: function(tooltipItem) {
                                    let label = tooltipItem.dataset.label || '';
                                    if (label) {
                                        label += ': ';
                                    }
                                    if (tooltipItem.parsed.x !== null) { // x for horizontal bar
                                        label += tooltipItem.parsed.x.toFixed(2) + ' days';
                                    }
                                    return label;
                                },
                                afterLabel: function(tooltipItem) {
                                    // Assuming dataPointsCounts array is accessible here and matches tooltipItem.dataIndex
                                    const dataPoints = dataPointsCounts[tooltipItem.dataIndex];
                                    return `(Based on ${dataPoints} student completions)`;
                                }
                            }
                        }
                    }
                }
            });
        })
        .catch(error => {
            console.error('Error fetching activity timing stats:', error);
            if(chartErrorDiv) chartErrorDiv.textContent = `Error loading chart data: ${error.message}`;
            if(chartErrorDiv) chartErrorDiv.style.display = 'block';
            canvasElement.style.display = 'none'; // Hide canvas on error
        });
});
