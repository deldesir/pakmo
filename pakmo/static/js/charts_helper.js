// Pakmo Chart Helpers

const ChartHelpers = {
    // Utility to generate random colors for chart datasets
    getRandomColor: function() {
        const r = Math.floor(Math.random() * 255);
        const g = Math.floor(Math.random() * 255);
        const b = Math.floor(Math.random() * 255);
        return `rgba(${r}, ${g}, ${b}, 0.7)`;
    },

    // Utility to generate an array of random colors
    getRandomColors: function(count) {
        const colors = [];
        for (let i = 0; i < count; i++) {
            colors.push(this.getRandomColor());
        }
        return colors;
    },

    // Example function to create a simple bar chart
    // canvasId: ID of the canvas element
    // chartLabel: Label for the dataset
    // labels: Array of strings for x-axis labels
    // data: Array of numbers for y-axis values
    createBarChart: function(canvasId, chartLabel, labels, data, chartTitle = 'Bar Chart') {
        const ctx = document.getElementById(canvasId);
        if (!ctx) {
            console.error(`ChartHelpers: Canvas element with ID '${canvasId}' not found.`);
            return null;
        }

        return new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: chartLabel,
                    data: data,
                    backgroundColor: this.getRandomColors(data.length),
                    borderColor: this.getRandomColors(data.length), // Or a single color for borders
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false, // Adjust as needed
                scales: {
                    y: {
                        beginAtZero: true
                    }
                },
                plugins: {
                    legend: {
                        position: 'top',
                    },
                    title: {
                        display: true,
                        text: chartTitle
                    }
                }
            }
        });
    },

    init: function() {
        if (typeof Chart === 'undefined') {
            console.error('Chart.js is not loaded. Make sure it is included in your HTML.');
            return;
        }
        // console.log('ChartHelpers initialized. Chart.js version:', Chart.version);
        // You can add more initialization logic here if needed
    }
};

// Initialize helpers when the script is loaded
// Or, you might want to call specific chart creation functions from your templates
// when the DOM is ready or data is available.
// For now, just basic init.
document.addEventListener('DOMContentLoaded', function() {
    ChartHelpers.init();
});
