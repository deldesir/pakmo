document.addEventListener('DOMContentLoaded', function() {
    const metricSelector = document.getElementById('metricSelector');
    const rangeSelector = document.getElementById('rangeSelector');
    const trendsLineChartCanvas = document.getElementById('trendsLineChart');
    const trendsChartErrorDiv = document.getElementById('trendsChartError');
    const trendsChartTitleElement = document.getElementById('trendsChartTitle');

    let trendsChartInstance = null;

    function showError(message) {
        if (trendsChartErrorDiv) {
            trendsChartErrorDiv.textContent = message;
            trendsChartErrorDiv.style.display = 'block';
        }
        if (trendsLineChartCanvas) trendsLineChartCanvas.style.display = 'none'; // Hide canvas
        console.error(message);
    }

    function hideError() {
        if (trendsChartErrorDiv) trendsChartErrorDiv.style.display = 'none';
        if (trendsLineChartCanvas) trendsLineChartCanvas.style.display = 'block'; // Show canvas
    }

    function fetchAndRenderChart() {
        if (!metricSelector || !rangeSelector || !trendsLineChartCanvas) {
            showError('Required page elements for chart are missing.');
            return;
        }

        const metric = metricSelector.value;
        const monthsRange = rangeSelector.value;
        const granularity = 'monthly'; // Hardcoded for V1

        const metricNameForDisplay = metricSelector.options[metricSelector.selectedIndex].text;
        const rangeNameForDisplay = rangeSelector.options[rangeSelector.selectedIndex].text;

        if (trendsChartTitleElement) {
            trendsChartTitleElement.textContent = `${metricNameForDisplay} - ${rangeNameForDisplay}`;
        }
        hideError();
        // Display a subtle loading indicator on the canvas perhaps, or on the card header
        // For simplicity, just ensuring errors are cleared.

        const apiUrl = `/api/v1/trends?metric=${metric}&granularity=${granularity}&months_range=${monthsRange}`;

        fetch(apiUrl)
            .then(response => {
                if (!response.ok) {
                    return response.json().then(err => {
                        throw new Error(err.message || `HTTP error! status: ${response.status}`);
                    });
                }
                return response.json();
            })
            .then(responseData => {
                // console.log('Trends Data:', responseData);
                if (!responseData || !responseData.trend_data || responseData.trend_data.length === 0) {
                    showError(`No trend data available for ${metricNameForDisplay} over the ${rangeNameForDisplay.toLowerCase()}.`);
                    if (trendsChartInstance) trendsChartInstance.destroy(); // Clear previous chart
                    return;
                }

                const labels = responseData.trend_data.map(d => d.period); // "YYYY-MM"
                const dataValues = responseData.trend_data.map(d => d.value);

                if (trendsChartInstance) {
                    trendsChartInstance.destroy();
                }

                const ctx = trendsLineChartCanvas.getContext('2d');
                trendsChartInstance = new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: labels,
                        datasets: [{
                            label: metricNameForDisplay,
                            data: dataValues,
                            fill: false,
                            borderColor: 'rgb(75, 192, 192)',
                            tension: 0.1,
                            pointRadius: 4,
                            pointBackgroundColor: 'rgb(75, 192, 192)',
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            y: {
                                beginAtZero: true,
                                title: {
                                    display: true,
                                    text: 'Count'
                                },
                                ticks: {
                                    stepSize: 1 // Ensure y-axis has integer ticks if counts are always integers
                                }
                            },
                            x: {
                                title: {
                                    display: true,
                                    text: 'Month'
                                }
                            }
                        },
                        plugins: {
                            legend: {
                                display: true, // True by default, but explicit
                                position: 'top',
                            },
                            title: { // Chart.js title, not the card header
                                display: true,
                                text: `${metricNameForDisplay} Trend (${rangeNameForDisplay})`
                            }
                        }
                    }
                });
            })
            .catch(error => {
                console.error('Error fetching or rendering trends chart:', error);
                showError(`Failed to load trend data: ${error.message}`);
                if (trendsChartInstance) trendsChartInstance.destroy();
            });
    }

    // Event listeners for selectors
    if (metricSelector) metricSelector.addEventListener('change', fetchAndRenderChart);
    if (rangeSelector) rangeSelector.addEventListener('change', fetchAndRenderChart);

    // Initial call to load chart
    fetchAndRenderChart();
});
