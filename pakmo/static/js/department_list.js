document.addEventListener('DOMContentLoaded', function() {
    const container = document.getElementById('departmentListContainer');
    if (!container) {
        console.error('departmentListContainer not found.');
        return;
    }

    container.innerHTML = '<p><em>Fetching department data...</em></p>';

    fetch('/api/v1/departments')
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(departments => {
            if (!departments || departments.length === 0) {
                container.innerHTML = '<p>No departments found.</p>'; // i18n for JS: needs different approach
                return;
            }

            let contentHtml = '<ul class="list-group">';
            departments.forEach(dept => {
                contentHtml += `
                    <li class="list-group-item d-flex justify-content-between align-items-center">
                        <a href="/dashboard/department/${dept.id}">${dept.name}</a>
                        <span class="badge bg-primary rounded-pill">${dept.total_users_count} Users</span>
                    </li>`;
            });
            contentHtml += '</ul>';
            container.innerHTML = contentHtml;
        })
        .catch(error => {
            console.error('Error fetching departments:', error);
            container.innerHTML = `<p class="alert alert-danger">Could not load department data: ${error.message}</p>`;
        });
});
