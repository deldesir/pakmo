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
        if (!selectElement) {
            console.error("populateDropdown: selectElement is null for defaultOptionText:", defaultOptionText);
            return;
        }
        selectElement.innerHTML = `<option value="">${escapeHtml(defaultOptionText)}</option>`;
        if (!items || !Array.isArray(items)) {
            console.warn("populateDropdown: items is not a valid array for", defaultOptionText, ". Received:", items);
            return;
        }
        items.forEach(item => {
            if (typeof item !== 'object' || item === null) {
                console.warn("populateDropdown: item is not an object for", defaultOptionText, ". Item:", item);
                return;
            }
            if (!(valueField in item) || !(textField in item)) {
                console.warn(`populateDropdown: item for ${defaultOptionText} missing '${valueField}' or '${textField}'. Item:`, item);
                return;
            }
            const option = document.createElement('option');
            option.value = item[valueField];
            option.textContent = item[textField]; // Removed escapeHtml() here
            selectElement.appendChild(option);
        });
    }

    // --- Fetch Initial Data for Filters ---
    function fetchFilterData() {
        console.log("Attempting to fetch courses...");
        fetch('/api/v1/courses')
            .then(response => {
                console.log("Courses API response status:", response.status);
                if (!response.ok) {
                    console.error("Courses API response not OK:", response);
                    throw new Error(`HTTP error! status: ${response.status} for courses`);
                }
                return response.json();
            })
            .then(data => {
                console.log("Courses data received:", data);
                populateDropdown(courseFilter, data, 'id', 'name', 'All Courses');
            })
            .catch(error => console.error('Error fetching courses:', error));

        console.log("Attempting to fetch departments...");
        fetch('/api/v1/departments')
            .then(response => {
                console.log("Departments API response status:", response.status);
                if (!response.ok) {
                    console.error("Departments API response not OK:", response);
                    throw new Error(`HTTP error! status: ${response.status} for departments`);
                }
                return response.json();
            })
            .then(data => {
                console.log("Departments data received:", data);
                populateDropdown(departmentFilter, data, 'id', 'name', 'All Departments');
            })
            .catch(error => console.error('Error fetching departments:', error));
    }

    // --- Main Data Fetching and Rendering ---
    async function fetchAndDisplayStudents() {
        console.log("fetchAndDisplayStudents: Called");
        studentsContainer.innerHTML = `<p class="text-center"><em>${escapeHtml('Loading students...')}</em></p>`;

        let studentsData;
        let templateText;
        // Default template text, used as ultimate fallback by getTemplate if all fetches fail
        const ultimateFallbackTemplate = "Hi {{student_name}}, checking in on your progress for \"{{course_name}}\". Let me know if you need any help!";


        // Inner function to fetch templates with fallback logic
        async function getTemplate() {
            const configuredTemplateKey = 'action_needed_whatsapp_default_template_name';
            const conventionalTemplateName = 'action_needed_whatsapp';
            let currentTemplateText = ultimateFallbackTemplate; // Start with ultimate fallback

            try { // 1. Try fetching configured template name from settings
                const settingResponse = await fetch(`/api/v1/settings/${configuredTemplateKey}`);
                if (settingResponse.ok) {
                    const settingData = await settingResponse.json();
                    if (settingData.value) {
                        const nameFromSettings = settingData.value;
                        try { // 1a. Try fetching template content by name from settings
                            const templateResponse = await fetch(`/api/v1/message_templates/${nameFromSettings}`);
                            if (templateResponse.ok) {
                                const templateData = await templateResponse.json();
                                if (templateData.template_text) {
                                    console.log(`Using template '${nameFromSettings}' (from settings) for Action Needed.`);
                                    return templateData.template_text; // SUCCESS from settings
                                }
                            }
                            console.warn(`Failed to fetch content for configured template '${nameFromSettings}', trying conventional name.`);
                        } catch (e) { console.error(`Error fetching content for '${nameFromSettings}':`, e); }
                    }
                }
            } catch (e) { console.error(`Error fetching setting '${configuredTemplateKey}':`, e); }

            try { // 2. Fallback: Try fetching template by conventional name
                const templateResponse = await fetch(`/api/v1/message_templates/${conventionalTemplateName}`);
                if (templateResponse.ok) {
                    const templateData = await templateResponse.json();
                    if (templateData.template_text) {
                        console.log(`Using conventional template '${conventionalTemplateName}' for Action Needed.`);
                        return templateData.template_text; // SUCCESS from conventional
                    }
                }
            } catch (e) { console.error(`Error fetching conventional template '${conventionalTemplateName}':`, e); }

            console.log("Using hardcoded JS default message for Action Needed.");
            return currentTemplateText; // Return ultimate JS fallback
        }

        try {
            // Step 1: Fetch Students
            const params = new URLSearchParams();
            if (courseFilter.value) params.append('course_id', courseFilter.value);
            if (departmentFilter.value) params.append('department_id', departmentFilter.value);
            if (statusFilter.value) params.append('status', statusFilter.value);
            if (minActivityGapFilter.value) params.append('min_activity_gap', minActivityGapFilter.value);
            if (progressMinFilter.value) params.append('progress_min', progressMinFilter.value);
            if (progressMaxFilter.value) params.append('progress_max', progressMaxFilter.value);
            params.append('sort_by', sortByFilter.value || 'last_name');
            params.append('sort_order', sortOrderFilter.value || 'asc');

            const studentResponse = await fetch(`/api/v1/students?${params.toString()}`);
            console.log("Student API response status:", studentResponse.status);
            if (!studentResponse.ok) {
                let errorDetail = `HTTP status ${studentResponse.status}`;
                try {
                    const errorData = await studentResponse.json();
                    errorDetail += `: ${errorData.message || JSON.stringify(errorData)}`;
                } catch (e) { errorDetail += ` - ${studentResponse.statusText || 'Failed to get error details'}`; }
                throw new Error(`Failed to fetch student data. ${errorDetail}`);
            }
            studentsData = await studentResponse.json();
            console.log("Students data parsed. Count:", studentsData ? studentsData.length : 'null/undefined');

            // Step 2: Fetch Template - TEMPORARILY USING FALLBACK DIRECTLY FOR DEBUGGING
            templateText = ultimateFallbackTemplate; // Directly use fallback
            // templateText = await getTemplate(); // Original call
            console.log("Template fetching complete (using direct fallback for debug). Template text length:", templateText ? templateText.length : 'null/undefined');

            // Step 3: Render
            console.log("Calling renderStudents...");
            renderStudents(studentsData, templateText);
            console.log("renderStudents finished.");

        } catch (error) {
            console.error('CRITICAL ERROR in fetchAndDisplayStudents pipeline:', error);
            let displayErrorMessage = "An unexpected error occurred while loading student data.";
            if (error && typeof error.message === 'string') {
                displayErrorMessage = `Error: ${error.message}`;
            } else {
                 try { displayErrorMessage = `Error: ${JSON.stringify(error)}`;}
                 catch(e) { displayErrorMessage = `Error: An unknown error occurred. Check console for details.`;}
            }
            // Ensure studentsContainer is definitely updated on error
            if (studentsContainer) {
                studentsContainer.innerHTML = `<p class="alert alert-danger">${escapeHtml(displayErrorMessage)}</p>`;
            } else {
                // Fallback if studentsContainer itself is missing, though initial check should prevent this
                alert("Error loading student data. Container missing.");
            }
        }
    }

    function renderStudents(students, whatsAppTemplate) {
        if (!students || students.length === 0) {
            studentsContainer.innerHTML = `<p class="text-center">${escapeHtml('No students match the current criteria.')}</p>`;
            return;
        }

        let contentHtml = '<div class="list-group">';
        students.forEach(student => {
            const studentFirstName = student.first_name || 'Student';
            let reasonForAction = `Activity Gap: ${student.activity_gap !== null ? student.activity_gap + ' days' : 'N/A'}`;
            let courseName = 'N/A';
            let courseId = null;
            let status = student.status || 'N/A';
            let progress = student.progress_percentage !== null ? student.progress_percentage + '%' : 'N/A';
            let lastActivity = student.last_activity_date ? new Date(student.last_activity_date).toLocaleDateString() : 'N/A';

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
                const primaryEnrollment = student.enrollments[0];
                courseName = primaryEnrollment.course_name || 'Multiple Courses';
                courseId = primaryEnrollment.course_id;
                status = primaryEnrollment.status || 'Varies';
                progress = primaryEnrollment.progress_percentage !== null ? primaryEnrollment.progress_percentage + '%' : 'Varies';
                lastActivity = primaryEnrollment.last_activity_date ? new Date(primaryEnrollment.last_activity_date).toLocaleDateString() : 'Varies';
                if (primaryEnrollment.activity_gap !== null) {
                    reasonForAction = `Activity Gap: ${primaryEnrollment.activity_gap} days in ${escapeHtml(courseName)}`;
                }
            }

            }

            let contactButtonsHtml = '';
            const personalPhone = student.phone_number;
            const profPhone = student.professional_phone_number;
            const studentFullName = escapeHtml(student.full_name); // Cache escaped name

            function generateMessage(template, studentName, crsName, reason) {
                return template
                    .replace(/{{student_name}}/g, escapeHtml(studentName))
                    .replace(/{{course_name}}/g, escapeHtml(crsName))
                    .replace(/{{reason_for_action}}/g, escapeHtml(reason))
                    .replace(/{{admin_name}}/g, ''); // Admin name placeholder
            }

            const baseMessage = generateMessage(whatsAppTemplate, studentFirstName, courseName, reasonForAction);

            if (personalPhone && profPhone) {
                const personalMsgEncoded = encodeURIComponent(baseMessage);
                const profMsgEncoded = encodeURIComponent(baseMessage); // Message content is same, only number differs

                contactButtonsHtml = `
                    <div class="btn-group btn-group-sm me-1">
                        <button type="button" class="btn btn-success dropdown-toggle" data-bs-toggle="dropdown" aria-expanded="false" title="Send WhatsApp to ${studentFullName}">
                            <i class="fab fa-whatsapp"></i> WhatsApp
                        </button>
                        <ul class="dropdown-menu">
                            <li><a class="dropdown-item" href="https://wa.me/${String(personalPhone).replace(/[^0-9]/g, '')}?text=${personalMsgEncoded}" target="_blank">Personal: ${escapeHtml(personalPhone)}</a></li>
                            <li><a class="dropdown-item" href="https://wa.me/${String(profPhone).replace(/[^0-9]/g, '')}?text=${profMsgEncoded}" target="_blank">Professional: ${escapeHtml(profPhone)}</a></li>
                        </ul>
                    </div>
                    <div class="btn-group btn-group-sm">
                        <button type="button" class="btn btn-info dropdown-toggle" data-bs-toggle="dropdown" aria-expanded="false" title="Call ${studentFullName}">
                            <i class="fas fa-phone"></i> Call
                        </button>
                        <ul class="dropdown-menu">
                            <li><a class="dropdown-item" href="tel:${String(personalPhone).replace(/[^0-9+]/g, '')}">Personal: ${escapeHtml(personalPhone)}</a></li>
                            <li><a class="dropdown-item" href="tel:${String(profPhone).replace(/[^0-9+]/g, '')}">Professional: ${escapeHtml(profPhone)}</a></li>
                        </ul>
                    </div>`;
            } else if (personalPhone) {
                const message = encodeURIComponent(baseMessage);
                contactButtonsHtml = `
                    <a href="https://wa.me/${String(personalPhone).replace(/[^0-9]/g, '')}?text=${message}" class="btn btn-sm btn-success me-1" target="_blank" title="WhatsApp ${studentFullName} (Personal)"><i class="fab fa-whatsapp"></i> WhatsApp</a>
                    <a href="tel:${String(personalPhone).replace(/[^0-9+]/g, '')}" class="btn btn-sm btn-info" title="Call ${studentFullName} (Personal)"><i class="fas fa-phone"></i> Call</a>`;
            } else if (profPhone) {
                const message = encodeURIComponent(baseMessage);
                contactButtonsHtml = `
                    <a href="https://wa.me/${String(profPhone).replace(/[^0-9]/g, '')}?text=${message}" class="btn btn-sm btn-success me-1" target="_blank" title="WhatsApp ${studentFullName} (Professional)"><i class="fab fa-whatsapp"></i> WhatsApp</a>
                    <a href="tel:${String(profPhone).replace(/[^0-9+]/g, '')}" class="btn btn-sm btn-info" title="Call ${studentFullName} (Professional)"><i class="fas fa-phone"></i> Call</a>`;
            } else {
                contactButtonsHtml = `
                    <button class="btn btn-sm btn-secondary me-1" disabled title="No phone for WhatsApp"><i class="fab fa-whatsapp"></i> WhatsApp</button>
                    <button class="btn btn-sm btn-secondary" disabled title="No phone to Call"><i class="fas fa-phone"></i> Call</button>`;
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
                    <div class="mt-2 action-buttons-row d-flex flex-wrap align-items-center">
                        ${contactButtonsHtml}
                        <a href="/dashboard/student/${student.id}" class="btn btn-sm btn-primary ms-1 my-1" title="View Student Details"><i class="fas fa-user-circle"></i> Details</a>
                        <button class="btn btn-sm btn-outline-primary log-contact-btn ms-1 my-1"
                                data-student-id="${student.id}"
                                data-student-name="${escapeHtml(student.full_name)}"
                                data-course-id="${courseId || ''}"
                                data-reason="${escapeHtml(reasonForAction)}">
                            <i class="fas fa-clipboard-list"></i> Log Contact
                        </button>
                        <a href="/admin/student/${student.id}/contact_logs" class="btn btn-sm btn-outline-secondary ms-1 my-1" title="View Full Contact History">
                            <i class="fas fa-history"></i> View Logs
                        </a>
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

            const form = document.getElementById('contactLogForm');
            console.log('Contact log form element:', form); // DEBUG
            let csrfTokenInput = null;
            let csrfToken = null;

            if (form) {
                console.log('Contact log form innerHTML:', form.innerHTML); // DEBUG
                csrfTokenInput = form.querySelector('input[name="csrf_token"]');
                console.log('CSRF token input found by form.querySelector:', csrfTokenInput); // DEBUG
            } else {
                console.error('#contactLogForm not found.');
                errorDiv.textContent = 'Error: Contact form not found. Please refresh the page.';
                errorDiv.style.display = 'block';
                return;
            }

            if (csrfTokenInput) {
                csrfToken = csrfTokenInput.value;
                console.log('CSRF token value:', csrfToken); // DEBUG
            } else {
                console.error('CSRF token input field (input[name="csrf_token"]) not found in #contactLogForm.');
                errorDiv.textContent = 'Error: CSRF token not found. Please refresh the page.';
                errorDiv.style.display = 'block';
                return;
            }

            fetch('/api/v1/contact_logs', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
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

    // --- Initializations ---
    fetchFilterData(); // Populate course/department dropdowns
    fetchAndDisplayStudents(); // Load students with default filters (which is effectively no filters for student data, but default sort)

    if (applyFiltersBtn) {
        applyFiltersBtn.addEventListener('click', fetchAndDisplayStudents);
    }
    console.log("Action Needed Dashboard JS loaded. Basic student fetch enabled for testing.");

});