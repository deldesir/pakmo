document.addEventListener('DOMContentLoaded', function() {
    const studentsContainer = document.getElementById('actionNeededStudentsContainer');
    const courseFilter = document.getElementById('courseFilter');
    const departmentFilter = document.getElementById('departmentFilter');
    const statusFilter = document.getElementById('statusFilter');
    const minActivityGapFilter = document.getElementById('minActivityGapFilter');
    const progressMinFilter = document.getElementById('progressMinFilter');
    const progressMaxFilter = document.getElementById('progressMaxFilter');
    const sortByFilter = document.getElementById('sortByFilter');
    const sortOrderFilter = document.getElementById('sortOrderFilter');
    const applyFiltersBtn = document.getElementById('applyFiltersBtn');

    if (!studentsContainer || !applyFiltersBtn) {
        console.error('Required page elements (studentsContainer or applyFiltersBtn) not found.');
        return;
    }

    // --- Helper Functions ---
    function escapeHtml(unsafe) {
        if (unsafe === null || unsafe === undefined) return '';
        return String(unsafe)
             .replace(/&/g, "&amp;")
             .replace(/</g, "&lt;")
             .replace(/>/g, "&gt;")
             .replace(/"/g, "&quot;")
             .replace(/'/g, "&#039;");
    }

    function populateDropdown(selectElement, items, valueField, textField, defaultOptionText) {
        if (!selectElement) return;
        selectElement.innerHTML = `<option value="">${escapeHtml(defaultOptionText)}</option>`;
        items.forEach(item => {
            const option = document.createElement('option');
            option.value = item[valueField];
            option.textContent = escapeHtml(item[textField]);
            selectElement.appendChild(option);
        });
    }

    // --- Fetch Initial Data for Filters ---
    function fetchFilterData() {
        // Fetch Courses
        fetch('/api/v1/courses')
            .then(response => response.json())
            .then(data => populateDropdown(courseFilter, data, 'id', 'name', 'All Courses'))
            .catch(error => console.error('Error fetching courses:', error));

        // Fetch Departments
        fetch('/api/v1/departments')
            .then(response => response.json())
            .then(data => populateDropdown(departmentFilter, data, 'id', 'name', 'All Departments'))
            .catch(error => console.error('Error fetching departments:', error));
    }

    // --- Main Data Fetching and Rendering ---
    function fetchAndDisplayStudents() {
        studentsContainer.innerHTML = `<p class="text-center"><em>${escapeHtml('Loading students...')}</em></p>`;

        const params = new URLSearchParams();
        if (courseFilter.value) params.append('course_id', courseFilter.value);
        if (departmentFilter.value) params.append('department_id', departmentFilter.value);
        if (statusFilter.value) params.append('status', statusFilter.value);
        if (minActivityGapFilter.value) params.append('min_activity_gap', minActivityGapFilter.value);
        if (progressMinFilter.value) params.append('progress_min', progressMinFilter.value);
        if (progressMaxFilter.value) params.append('progress_max', progressMaxFilter.value);
        if (sortByFilter.value) params.append('sort_by', sortByFilter.value);
        if (sortOrderFilter.value) params.append('sort_order', sortOrderFilter.value);

        // The API /api/v1/students needs to be updated to return student details directly,
        // including relevant enrollment information if filtered by course/status/progress.
        // For now, we assume the API will return a list of students with enough details
        // or that we might still need to fetch full details if the response is just summaries.
        // Ideally, the API should handle all filtering and sorting and return the exact data needed.
        fetch(`/api/v1/students?${params.toString()}`)
            .then(response => {
                if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
                return response.json();
            })
            .then(students => {
                renderStudents(students);
            })
            .catch(error => {
                console.error('Error fetching students:', error);
                studentsContainer.innerHTML = `<p class="alert alert-danger">${escapeHtml('Could not load student data: ' + error.message)}</p>`;
            });
    }

    function renderStudents(students) {
        if (!students || students.length === 0) {
            studentsContainer.innerHTML = `<p class="text-center">${escapeHtml('No students match the current criteria.')}</p>`;
            return;
        }

        let contentHtml = '<div class="list-group">';
        students.forEach(student => {
            // Assuming the API now returns students with their relevant enrollments if filtered,
            // or at least enough information. This part might need adjustment based on actual API response.
            // For simplicity, let's assume each 'student' object now has a 'relevant_enrollment' field
            // if specific enrollment criteria (course, status, progress) were used.
            // Otherwise, we display general student info or a summary of their needs.

            const studentFirstName = student.first_name || 'Student';
            // Defaulting reason, ideally comes from API based on why they are "action needed"
            let reasonForAction = `Activity Gap: ${student.activity_gap !== null ? student.activity_gap + ' days' : 'N/A'}`;
            let courseName = 'N/A';
            let courseId = null;
            let status = student.status || 'N/A'; // General status if not specific to an enrollment
            let progress = student.progress_percentage !== null ? student.progress_percentage + '%' : 'N/A';
            let lastActivity = student.last_activity_date ? new Date(student.last_activity_date).toLocaleDateString() : 'N/A';

            // If the API provides specific enrollment details that made the student "actionable"
            // This is a placeholder for how such data might be structured.
            // The API will need to be designed to provide this.
            if (student.relevant_enrollment) {
                const enrollment = student.relevant_enrollment;
                courseName = enrollment.course_name || 'N/A Course';
                courseId = enrollment.course_id;
                status = enrollment.status || 'N/A';
                progress = enrollment.progress_percentage !== null ? enrollment.progress_percentage + '%' : 'N/A';
                lastActivity = enrollment.last_activity_date ? new Date(enrollment.last_activity_date).toLocaleDateString() : 'N/A';
                if (enrollment.activity_gap !== null) {
                     reasonForAction = `Activity Gap: ${enrollment.activity_gap} days in ${escapeHtml(courseName)}`;
                } else if (status === "Not Started" || (enrollment.progress_percentage !== null && enrollment.progress_percentage < 10)) {
                    reasonForAction = `Low Engagement in ${escapeHtml(courseName)}`;
                }
            } else if (student.enrollments && student.enrollments.length > 0) {
                // Fallback: if there's no single "relevant_enrollment", try to use the first one or summarize.
                // This logic might become complex if a student has many enrollments matching broad criteria.
                // The API should ideally pinpoint why a student is on the list.
                const primaryEnrollment = student.enrollments[0]; // Example: take the first one
                courseName = primaryEnrollment.course_name || 'Multiple Courses';
                courseId = primaryEnrollment.course_id;
                status = primaryEnrollment.status || 'Varies';
                progress = primaryEnrollment.progress_percentage !== null ? primaryEnrollment.progress_percentage + '%' : 'Varies';
                lastActivity = primaryEnrollment.last_activity_date ? new Date(primaryEnrollment.last_activity_date).toLocaleDateString() : 'Varies';
                if (primaryEnrollment.activity_gap !== null) {
                    reasonForAction = `Activity Gap: ${primaryEnrollment.activity_gap} days in ${escapeHtml(courseName)}`;
                }
            }


            let whatsappButtonHtml = `<button class="btn btn-sm btn-secondary" disabled title="No phone number">WhatsApp</button>`;
            if (student.phone_number) {
                const cleanedPhoneNumber = String(student.phone_number).replace(/[^0-9]/g, '');
                if (cleanedPhoneNumber) {
                    const message = `Hi ${escapeHtml(studentFirstName)}, checking in on your progress for "${escapeHtml(courseName)}". Let me know if you need any help!`;
                    const encodedMessage = encodeURIComponent(message);
                    const whatsappUrl = `https://wa.me/${cleanedPhoneNumber}?text=${encodedMessage}`;
                    whatsappButtonHtml = `<a href="${whatsappUrl}" class="btn btn-sm btn-success" target="_blank" title="Send WhatsApp to ${escapeHtml(student.full_name)}">WhatsApp</a>`;
                } else {
                    whatsappButtonHtml = `<button class="btn btn-sm btn-secondary" disabled title="Invalid phone format">WhatsApp</button>`;
                }
            }

            contentHtml += `
                <div class="list-group-item list-group-item-action flex-column align-items-start mb-2 p-3 shadow-sm">
                    <div class="d-flex w-100 justify-content-between">
                        <h5 class="mb-1">${escapeHtml(student.full_name)} (#${student.id})</h5>
                        <small class="text-muted">Last Activity: ${escapeHtml(lastActivity)}</small>
                    </div>
                    <p class="mb-1">
                        <strong>Course:</strong> ${escapeHtml(courseName)} ${courseId ? `(ID: ${courseId})` : ''}<br>
                        <strong>Status:</strong> ${escapeHtml(status)} |
                        <strong>Progress:</strong> ${escapeHtml(progress)} <br>
                        <em>Reason for attention: ${escapeHtml(reasonForAction)}</em>
                    </p>
                    <div class="mt-2">
                        ${whatsappButtonHtml}
                        <a href="/dashboard/student/${student.id}" class="btn btn-sm btn-info ms-1">View Details</a>
                        <button class="btn btn-sm btn-outline-primary log-contact-btn ms-1"
                                data-student-id="${student.id}"
                                data-student-name="${escapeHtml(student.full_name)}"
                                data-course-id="${courseId || ''}"
                                data-reason="${escapeHtml(reasonForAction)}">
                            Log Contact
                        </button>
                    </div>
                    ${renderLastContact(student.contact_history)}
                </div>`;
        });
        contentHtml += '</div>';
        studentsContainer.innerHTML = contentHtml;
    }


    function renderLastContact(contactHistory) {
        if (!contactHistory || contactHistory.length === 0) {
            return '<p class="mt-1 mb-0 text-muted"><small><em>No contact history recorded.</em></small></p>';
        }
        const lastLog = contactHistory[0]; // Most recent due to ordering in serializer
        let contactInfo = `<p class="mt-1 mb-0 text-muted"><small><strong>Last Contact:</strong> ${new Date(lastLog.contact_date).toLocaleDateString()}`;
        if (lastLog.contacted_by_name && lastLog.contacted_by_name !== "N/A") {
            contactInfo += ` by ${escapeHtml(lastLog.contacted_by_name)}`;
        }
        if (lastLog.method) {
            contactInfo += ` via ${escapeHtml(lastLog.method)}`;
        }
        // Reason is already part of the main display for why they are on this list.
        // if (lastLog.reason) {
        //     contactInfo += ` for "${escapeHtml(lastLog.reason)}"`;
        // }
        if (lastLog.notes && lastLog.notes.length > 0) {
            const truncatedNotes = lastLog.notes.length > 60 ? lastLog.notes.substring(0, 60) + "..." : lastLog.notes;
            contactInfo += `<br><em>Notes: ${escapeHtml(truncatedNotes)}</em>`;
        }
        contactInfo += '</small></p>';
        return contactInfo;
    }

    function escapeHtml(unsafe) {
        if (unsafe === null || unsafe === undefined) return '';
        return String(unsafe) // Ensure it's a string
             .replace(/&/g, "&amp;")
             .replace(/</g, "&lt;")
             .replace(/>/g, "&gt;")
             .replace(/"/g, "&quot;")
             .replace(/'/g, "&#039;");
    }

    // Event Listener for "Log Contact" buttons (using event delegation)
    studentsContainer.addEventListener('click', function(event) {
        if (event.target.classList.contains('log-contact-btn')) {
            const button = event.target;
            const studentId = button.dataset.studentId;
            const studentName = button.dataset.studentName;
            const courseId = button.dataset.courseId;
            const reason = button.dataset.reason;

            document.getElementById('logStudentId').value = studentId;
            document.getElementById('contactLogStudentName').textContent = studentName;
            document.getElementById('logCourseId').value = courseId;
            document.getElementById('logReason').value = reason;
            document.getElementById('logNotes').value = ''; // Clear previous notes
            document.getElementById('contactLogError').style.display = 'none'; // Hide previous errors

            const contactModal = new bootstrap.Modal(document.getElementById('contactLogModal'));
            contactModal.show();
        }
    });

    // Event Listener for "Save Log" button in Modal
    const saveLogBtn = document.getElementById('saveContactLogBtn');
    if (saveLogBtn) {
        saveLogBtn.addEventListener('click', function() {
            const studentId = document.getElementById('logStudentId').value;
            const courseId = document.getElementById('logCourseId').value;
            const method = document.getElementById('logMethod').value;
            const reason = document.getElementById('logReason').value;
            const notes = document.getElementById('logNotes').value;
            const errorDiv = document.getElementById('contactLogError');

            const logData = {
                student_id: parseInt(studentId),
                course_id: courseId ? parseInt(courseId) : null,
                method: method,
                reason: reason,
                notes: notes
            };

            fetch('/api/v1/contact_logs', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    // Add CSRF token header here if/when needed
                    // 'X-CSRFToken': '{{ csrf_token() }}' // This would be for Jinja templates, need JS solution
                },
                body: JSON.stringify(logData)
            })
            .then(response => {
                if (!response.ok) {
                    return response.json().then(err => { throw err; });
                }
                return response.json();
            })
            .then(data => {
                // console.log('Contact log saved:', data);
                const contactModalInstance = bootstrap.Modal.getInstance(document.getElementById('contactLogModal'));
                if (contactModalInstance) {
                    contactModalInstance.hide();
                }
                // Optionally, update UI for the student in the list
                // For example, find the button that was clicked and change its text or add a badge.
                // This part can be enhanced later. For now, just closing the modal.
                alert('Contact log saved successfully!'); // Simple feedback
            })
            .catch(error => {
                console.error('Error saving contact log:', error);
                errorDiv.textContent = `Error: ${error.message || 'Could not save log.'} ${error.error ? '('+error.error+')' : ''}`;
                if (error.details) { // If backend provides more details
                     errorDiv.textContent += ` Details: ${JSON.stringify(error.details)}`;
                }
                errorDiv.style.display = 'block';
            });
        });
    }

    // Clear form and student-specific info when modal is hidden
    const contactLogModalElement = document.getElementById('contactLogModal');
    if (contactLogModalElement) {
        contactLogModalElement.addEventListener('hidden.bs.modal', function () {
            document.getElementById('contactLogForm').reset();
            document.getElementById('contactLogStudentName').textContent = '';
            document.getElementById('logStudentId').value = '';
            document.getElementById('logCourseId').value = '';
            document.getElementById('logReason').value = '';
            document.getElementById('contactLogError').style.display = 'none';
        });
    }
});
