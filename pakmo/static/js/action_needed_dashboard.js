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

    // WhatsApp Reason Modal Elements
    const whatsAppReasonModalElement = document.getElementById('whatsappReasonModal');
    let whatsAppReasonModalInstance = null; // To store Bootstrap modal instance
    const whatsappModalStudentName = document.getElementById('whatsappModalStudentName');
    const whatsappModalStudentIdInput = document.getElementById('whatsappModalStudentId');
    const whatsappReasonSelect = document.getElementById('whatsappReasonSelect');
    const whatsappPhoneNumberSelect = document.getElementById('whatsappPhoneNumberSelect');
    const whatsappPhoneNumberStatic = document.getElementById('whatsappPhoneNumberStatic');
    const whatsappMessagePreview = document.getElementById('whatsappMessagePreview');
    const sendWhatsAppModalBtn = document.getElementById('sendWhatsAppModalBtn');
    const whatsappModalError = document.getElementById('whatsappModalError');
    let genericManualReasonsPopulated = false; // Flag for populating manual reasons dropdown

    // Contact Log Modal Elements
    const contactLogModalElement = document.getElementById('contactLogModal');
    const logMethodSelect = document.getElementById('logMethod');
    const logReasonInput = document.getElementById('logReason'); // Existing text input
    const logReasonSelectContainer = document.getElementById('logReasonSelectContainer');
    const logReasonSelect = document.getElementById('logReasonSelect'); // New dropdown

    const GENERIC_CONTACT_REASONS = [
        "Follow-up on progress",
        "Discussing assignment/submission",
        "Addressing technical issue",
        "Well-being check-in",
        "Administrative matter",
        "Initial welcome/introduction",
        "Scheduling a meeting",
        "Other (please specify in notes)"
    ];


    if (!studentsContainer || !applyFiltersBtn || !whatsAppReasonModalElement || !contactLogModalElement || !logMethodSelect || !logReasonInput || !logReasonSelectContainer || !logReasonSelect) {
        console.error('One or more required page elements are missing. Dashboard functionality may be impaired.');
        return;
    }
    if (whatsAppReasonModalElement) { // Initialize modal instance
        whatsAppReasonModalInstance = new bootstrap.Modal(whatsAppReasonModalElement);
    }


    // Store fetched templates to avoid re-fetching
    const fetchedTemplatesCache = {};
    let currentModalStudentData = null; // To store student data for the currently open modal
    const lastWhatsAppReasonForStudent = {}; // To store the last selected WhatsApp reason for a student


    // --- Helper Functions ---
    function renderTemplate(templateString, data) {
        if (typeof templateString !== 'string') {
            console.error("renderTemplate: templateString is not a string.", templateString);
            return ""; // Or throw an error
        }
        if (typeof data !== 'object' || data === null) {
            console.error("renderTemplate: data is not an object. Template:", templateString, "Data:", data);
            return templateString; // Or throw an error, or return templateString as is
        }
        // console.log(`%c[renderTemplate] Processing template:`, "color: green;", templateString, "With data:", JSON.parse(JSON.stringify(data))); // Debug log

        return templateString.replace(/\{\{(.*?)\}\}/g, (match, path) => {
            const trimmedPath = path.trim();
            // console.log(`%c[renderTemplate] Attempting to resolve placeholder: {{${trimmedPath}}}`, "color: purple;"); // Debug log
            const keys = trimmedPath.split('.');
            let currentValue = data;
            let found = true;

            for (let i = 0; i < keys.length; i++) {
                const key = keys[i];
                // console.log(`%c[renderTemplate]   - Traversing key: '${key}', current object segment:`, "color: gray;", currentValue); // Debug log
                if (currentValue && typeof currentValue === 'object' && key in currentValue) {
                    currentValue = currentValue[key];
                } else {
                    // console.warn(`%c[renderTemplate]   - Key '${key}' not found in segment. Path: {{${trimmedPath}}}. Segment:`, "color: orange;", currentValue); // Debug log
                    found = false;
                    break;
                }
            }

            if (found) {
                const finalValue = (currentValue === null || currentValue === undefined) ? "" : String(currentValue);
                // console.log(`%c[renderTemplate] Resolved "{{${trimmedPath}}}" to: "${finalValue}"`, "color: green;"); // Debug log
                return finalValue;
            } else {
                // console.warn(`%c[renderTemplate] Failed to resolve "{{${trimmedPath}}}". Returning empty string.`, "color: red;"); // Debug log
                return ""; // Replace with empty string if path is invalid
            }
        });
    }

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
        // let templateText; // No longer needed here as modal handles its own template logic.
        // Default template text, used as ultimate fallback by getTemplate if all fetches fail - This specific fallback is now part of fetchTemplateText
        // const ultimateFallbackTemplate = "Hi {{student_name}}, checking in on your progress for \"{{course_name}}\". Let me know if you need any help!";

        // The getTemplate() function is removed as its purpose is superseded by the modal's template logic.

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

            // Step 2: Fetch Template for original list rendering (now removed)
            // templateText = await getTemplate(); // This line is removed.
            // console.log("Template fetching complete. Template text length:", templateText ? templateText.length : 'null/undefined'); // This line is removed.

            // Step 3: Render
            console.log("Calling renderStudents...");
            renderStudents(studentsData); // Call without templateText, as it's no longer used by renderStudents for list generation.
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

    function renderStudents(students) { // Removed whatsAppTemplate parameter
        if (!students || students.length === 0) {
            studentsContainer.innerHTML = `<p class="text-center">${escapeHtml('No students match the current criteria.')}</p>`;
            return;
        }

        let contentHtml = '<div class="list-group">';
        students.forEach(student => {
            try {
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

            let contactButtonsHtml = '';
            const personalPhone = student.phone_number;
            const profPhone = student.professional_phone_number;
            const studentFullName = escapeHtml(student.full_name); // Cache escaped name

            // The generateMessage function is no longer needed here as modal uses renderTemplate
            // function generateMessage(template, studentName, crsName, reason) {
            //     return template
            //         .replace(/{{student_name}}/g, escapeHtml(studentName))
            //         .replace(/{{course_name}}/g, escapeHtml(crsName))
            //         .replace(/{{reason_for_action}}/g, escapeHtml(reason))
            //         .replace(/{{admin_name}}/g, ''); // Admin name placeholder
            // }

            // const baseMessage = generateMessage(whatsAppTemplate, studentFirstName, courseName, reasonForAction); // This line was already commented out.

            // New WhatsApp button that triggers the modal
            let whatsAppModalButtonHtml = '';
            if (personalPhone || profPhone) { // Only show button if there's at least one phone number
                whatsAppModalButtonHtml = `
                    <button type="button" class="btn btn-sm btn-success me-1 open-whatsapp-modal-btn"
                            data-student-id="${student.id}"
                            title="Send WhatsApp to ${studentFullName}">
                        <i class="fab fa-whatsapp"></i> WhatsApp
                    </button>`;
            } else {
                whatsAppModalButtonHtml = `
                    <button class="btn btn-sm btn-secondary me-1" disabled title="No phone for WhatsApp"><i class="fab fa-whatsapp"></i> WhatsApp</button>`;
            }

            // Keep existing Call buttons logic (can be refactored later if needed)
            let callButtonsHtml = '';
            if (personalPhone && profPhone) {
                callButtonsHtml = `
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
                callButtonsHtml = `<a href="tel:${String(personalPhone).replace(/[^0-9+]/g, '')}" class="btn btn-sm btn-info" title="Call ${studentFullName} (Personal)"><i class="fas fa-phone"></i> Call</a>`;
            } else if (profPhone) {
                callButtonsHtml = `<a href="tel:${String(profPhone).replace(/[^0-9+]/g, '')}" class="btn btn-sm btn-info" title="Call ${studentFullName} (Professional)"><i class="fas fa-phone"></i> Call</a>`;
            } else {
                callButtonsHtml = `<button class="btn btn-sm btn-secondary" disabled title="No phone to Call"><i class="fas fa-phone"></i> Call</button>`;
            }

            contactButtonsHtml = whatsAppModalButtonHtml + callButtonsHtml;


            // Store the full student object on the student's list item for easy retrieval
            const studentDataString = escapeHtml(JSON.stringify(student));

            contentHtml += `
                <div class="list-group-item list-group-item-action flex-column align-items-start mb-2 p-3 shadow-sm" data-student-json="${studentDataString}" id="student-item-${student.id}">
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
            } catch (e) {
                console.error("Error rendering a student item:", e, "Student data:", student);
                // Optionally, add a placeholder to contentHtml indicating this student item failed to render
                // contentHtml += `<div class="list-group-item text-danger">Error rendering student ID: ${student ? student.id : 'Unknown'}. Check console.</div>`;
            }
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

    // Event Listener for "Log Contact" and "Open WhatsApp Modal" buttons (using event delegation)
    studentsContainer.addEventListener('click', async function(event) { // Made async for template fetching
        const targetButton = event.target.closest('button'); // Get the button element, even if icon is clicked
        if (!targetButton) return;

        if (targetButton.classList.contains('log-contact-btn')) {
            const studentId = targetButton.dataset.studentId;
            const studentName = targetButton.dataset.studentName;
            const courseId = targetButton.dataset.courseId;
            let reason = targetButton.dataset.reason; // Default reason

            // Check if there's a more specific reason from a recent WhatsApp interaction
            if (lastWhatsAppReasonForStudent[studentId]) {
                reason = lastWhatsAppReasonForStudent[studentId];
            }

            document.getElementById('logStudentId').value = studentId;
            document.getElementById('contactLogStudentName').textContent = studentName;
            document.getElementById('logCourseId').value = courseId;
            // logReasonInput.value will be set by setupContactLogModal
            document.getElementById('logNotes').value = '';
            document.getElementById('contactLogError').style.display = 'none';

            setupContactLogModal(studentId, reason); // Pass studentId and default/WhatsApp reason

            const contactModal = new bootstrap.Modal(contactLogModalElement);
            contactModal.show();
        } else if (targetButton.classList.contains('open-whatsapp-modal-btn')) {
            const studentId = targetButton.dataset.studentId;
            // console.log("WhatsApp Modal Button Clicked. Student ID:", studentId); // Debug log

            const studentItemDiv = document.getElementById(`student-item-${studentId}`);
            if (!studentItemDiv) {
                console.error(`Could not find student item div for ID: ${studentId}`);
                return;
            }
            const studentDataString = studentItemDiv.dataset.studentJson;
            if (!studentDataString) {
                console.error(`No student data found on item div for ID: ${studentId}`);
                return;
            }

            try {
                currentModalStudentData = JSON.parse(studentDataString);
            } catch (e) {
                console.error("Failed to parse student JSON data:", e, studentDataString);
                whatsappModalError.textContent = "Error: Could not load student data for the modal.";
                whatsappModalError.style.display = 'block';
                whatsAppReasonModalInstance.show(); // Show modal to display error
                return;
            }

            if (!currentModalStudentData) {
                console.error("Parsed student data is null or undefined.");
                return;
            }

            whatsappModalError.style.display = 'none'; // Clear previous errors
            whatsappModalStudentName.textContent = currentModalStudentData.full_name || 'Student';
            whatsappModalStudentIdInput.value = currentModalStudentData.id;

            // console.log("%c[MODAL DATA] currentModalStudentData:", "color: blue; font-weight: bold;", JSON.parse(JSON.stringify(currentModalStudentData))); // Debug log

            // Define reason categories and their conditions/template names
            // The templateName here is the *convention-based* fallback.
            // The actual template name to use will be determined by checking site settings.
            const reasonDefinitions = [
                {
                    key: "gap_gt_14", // Used for site setting key construction
                    condition: (s) => s.relevant_enrollment && s.relevant_enrollment.activity_gap > 14,
                    displayText: `High Activity Gap (> 14 days) - ${currentModalStudentData.relevant_enrollment?.activity_gap} days`,
                    conventionTemplateName: "action_needed_activity_gap_gt_14"
                },
                {
                    key: "gap_gt_7",
                    condition: (s) => s.relevant_enrollment && s.relevant_enrollment.activity_gap > 7 && (!s.relevant_enrollment.activity_gap || s.relevant_enrollment.activity_gap <= 14),
                    displayText: `Activity Gap (> 7 days) - ${currentModalStudentData.relevant_enrollment?.activity_gap} days`,
                    conventionTemplateName: "action_needed_activity_gap_gt_7"
                },
                {
                    key: "progress_lt_20_percent",
                    condition: (s) => s.relevant_enrollment && s.relevant_enrollment.progress_percentage < 20 && s.relevant_enrollment.status !== "Not Started",
                    displayText: `Low Progress (< 20%) - ${currentModalStudentData.relevant_enrollment?.progress_percentage}%`,
                    conventionTemplateName: "action_needed_progress_lt_20_percent"
                },
                {
                    key: "status_not_started",
                    condition: (s) => s.relevant_enrollment && s.relevant_enrollment.status === "Not Started",
                    displayText: "Status: Not Started",
                    conventionTemplateName: "action_needed_status_not_started"
                },
                {
                    key: "status_inactive",
                    condition: (s) => s.relevant_enrollment && s.relevant_enrollment.status === "Inactive",
                    displayText: "Status: Inactive",
                    conventionTemplateName: "action_needed_status_inactive"
                }
            ];

            let applicableReasonsRaw = reasonDefinitions.filter(r => r.condition(currentModalStudentData));

            // Add general check-in (its template name determination will be special later)
            applicableReasonsRaw.push({
                key: "general_checkin",
                displayText: "General Check-in",
                conventionTemplateName: "action_needed_general_checkin", // Fallback if site setting not used
                isGeneralCheckin: true // Flag for special handling
            });
            // console.log("[Debug] applicableReasonsRaw (after initial condition filter & adding general):", JSON.parse(JSON.stringify(applicableReasonsRaw))); // Debug log

            // Asynchronously determine the actual template name for each applicable reason
            // by checking site settings first, then falling back to convention.
            const applicableReasonsPromises = applicableReasonsRaw.map(async (reason) => {
                let finalTemplateName = reason.conventionTemplateName;
                let siteSettingKey;

                if (reason.isGeneralCheckin) {
                    // For General Check-in, the site setting key is 'action_needed_whatsapp_default_template_name' (Step 5)
                    siteSettingKey = 'action_needed_whatsapp_default_template_name';
                } else {
                    siteSettingKey = `template_name_for_${reason.key}`;
                }

                // console.log(`[Debug] Processing reason: Key='${reason.key}', Display='${reason.displayText}', SiteSettingKey='${siteSettingKey}', ConventionTemplate='${reason.conventionTemplateName}'`); // Debug log

                try {
                    const settingResponse = await fetch(`/api/v1/settings/${siteSettingKey}`);
                    if (settingResponse.ok) {
                        const settingData = await settingResponse.json();
                        if (settingData.value) {
                            finalTemplateName = settingData.value; // Use template name from site setting
                            console.log(`Reason '${reason.displayText}' using template from setting '${siteSettingKey}': ${finalTemplateName}`);
                        } else {
                             console.log(`Reason '${reason.displayText}' - setting '${siteSettingKey}' is empty, using convention: ${finalTemplateName}`);
                        }
                    } else {
                        console.log(`Reason '${reason.displayText}' - setting '${siteSettingKey}' not found (status ${settingResponse.status}), using convention: ${finalTemplateName}`);
                    }
                } catch (e) {
                    console.error(`Error fetching site setting '${siteSettingKey}' for reason '${reason.displayText}', using convention. Error:`, e);
                }
                return { ...reason, finalTemplateName: finalTemplateName }; // Return new object with finalTemplateName
            });

            const applicableReasons = await Promise.all(applicableReasonsPromises);
            // console.log("[Debug] applicableReasons (after site setting lookup):", JSON.parse(JSON.stringify(applicableReasons))); // Debug log

            // Remove duplicates based on finalTemplateName, preferring more specific reasons if displayText differs
            // but keeping the most specific displayText if template names end up being the same.
            const uniqueReasons = [];
            const seenFinalTemplateNames = new Set();
            // Prioritize non-general check-in reasons
            applicableReasons.sort((a,b) => (a.isGeneralCheckin ? 1 : 0) - (b.isGeneralCheckin ? 1 : 0));

            for (const reason of applicableReasons) {
                if (!seenFinalTemplateNames.has(reason.finalTemplateName)) {
                    uniqueReasons.push(reason);
                    seenFinalTemplateNames.add(reason.finalTemplateName);
                } else {
                    // If template name is already seen, we might prefer the one that's not general check-in,
                    // or one with a more specific display text if that's relevant.
                    // Current sort order handles keeping the specific one if it comes first.
                    // If general check-in maps to an already listed specific template, it will be skipped.
                    console.log(`Skipping reason '${reason.displayText}' as its final template '${reason.finalTemplateName}' is already in use by another reason.`);
                }
            }
            // Ensure general check-in is present if all specific reasons were filtered out or it's the only one
             if (uniqueReasons.length === 0 && applicableReasons.find(r => r.isGeneralCheckin)) {
                uniqueReasons.push(applicableReasons.find(r => r.isGeneralCheckin));
            }
            // console.log("[Debug] uniqueReasons (before populating dropdown):", JSON.parse(JSON.stringify(uniqueReasons))); // Debug log


            whatsappReasonSelect.innerHTML = ''; // Clear existing options
            if (uniqueReasons.length === 0) {
                whatsappReasonSelect.innerHTML = '<option value="">No reasons applicable or configured.</option>';
            } else {
                uniqueReasons.forEach(reason => {
                    const option = document.createElement('option');
                    option.value = reason.finalTemplateName; // Use the resolved template name
                    option.textContent = reason.displayText;
                    whatsappReasonSelect.appendChild(option);
                });
            }

            // Populate phone numbers
            whatsappPhoneNumberSelect.innerHTML = '';
            const personalPhone = currentModalStudentData.phone_number;
            const profPhone = currentModalStudentData.professional_phone_number;

            if (personalPhone && profPhone) {
                whatsappPhoneNumberSelect.style.display = 'block';
                whatsappPhoneNumberStatic.style.display = 'none';
                whatsappPhoneNumberSelect.add(new Option(`Personal: ${personalPhone}`, personalPhone));
                whatsappPhoneNumberSelect.add(new Option(`Professional: ${profPhone}`, profPhone));
            } else if (personalPhone) {
                whatsappPhoneNumberSelect.style.display = 'none';
                whatsappPhoneNumberStatic.textContent = `Personal: ${personalPhone}`;
                whatsappPhoneNumberStatic.style.display = 'block';
                // Add a hidden option to select for single number case
                const opt = new Option(`Personal: ${personalPhone}`, personalPhone, true, true);
                opt.hidden = true;
                whatsappPhoneNumberSelect.add(opt);

            } else if (profPhone) {
                whatsappPhoneNumberSelect.style.display = 'none';
                whatsappPhoneNumberStatic.textContent = `Professional: ${profPhone}`;
                whatsappPhoneNumberStatic.style.display = 'block';
                const opt = new Option(`Professional: ${profPhone}`, profPhone, true, true);
                opt.hidden = true;
                whatsappPhoneNumberSelect.add(opt);
            } else {
                whatsappPhoneNumberSelect.style.display = 'none';
                whatsappPhoneNumberStatic.textContent = "No phone number available.";
                whatsappPhoneNumberStatic.style.display = 'block';
            }

            // Trigger message preview update for the default selected reason
            await updateWhatsAppMessagePreview();

            if(whatsAppReasonModalInstance) whatsAppReasonModalInstance.show();
        }
    });

    async function fetchTemplateText(templateName) {
        if (fetchedTemplatesCache[templateName]) {
            return fetchedTemplatesCache[templateName];
        }
        if (!templateName || templateName === "null" || templateName === "undefined") { // Handle cases where templateName might be invalid
             console.warn(`fetchTemplateText: Invalid template name "${templateName}". Using fallback.`);
             return "Hi {{first_name}}, this is a general check-in regarding your course {{relevant_enrollment.course_name}}. How are things going?"; // Fallback
        }
        try {
            const response = await fetch(`/api/v1/message_templates/${templateName}`);
            if (!response.ok) {
                if (response.status === 404) {
                     console.warn(`Template "${templateName}" not found. Using fallback message.`);
                } else {
                    console.error(`Error fetching template "${templateName}": ${response.status}`);
                }
                // Fallback message if template not found or error
                return "Hi {{first_name}}, we're checking in on your progress for the course: {{relevant_enrollment.course_name}}. Please let us know if you need any help. (Template not found: "+templateName+")";
            }
            const data = await response.json();
            fetchedTemplatesCache[templateName] = data.template_text;
            return data.template_text;
        } catch (error) {
            console.error(`Error fetching template "${templateName}":`, error);
            // Fallback message on network error etc.
            return "Hi {{first_name}}, there was an issue loading the message template. We wanted to check on your course: {{relevant_enrollment.course_name}}.";
        }
    }

    async function updateWhatsAppMessagePreview() {
        const selectedTemplateName = whatsappReasonSelect.value;
        if (!selectedTemplateName || !currentModalStudentData) {
            whatsappMessagePreview.textContent = 'Select a reason to see the message preview.';
            return;
        }
        whatsappMessagePreview.textContent = 'Loading template...';
        try {
            const templateText = await fetchTemplateText(selectedTemplateName);
            const message = renderTemplate(templateText, currentModalStudentData);
            whatsappMessagePreview.textContent = message;
        } catch (e) {
            whatsappMessagePreview.textContent = 'Error loading message preview.';
            console.error("Error updating preview:", e);
        }
    }

    if (whatsappReasonSelect) {
        whatsappReasonSelect.addEventListener('change', updateWhatsAppMessagePreview);
    }

    if (sendWhatsAppModalBtn) {
        sendWhatsAppModalBtn.addEventListener('click', function() {
            const selectedPhoneNumber = whatsappPhoneNumberSelect.value;
            const messageText = whatsappMessagePreview.textContent;
            const studentId = whatsappModalStudentIdInput.value; // Get student ID from the modal

            if (!selectedPhoneNumber) {
                whatsappModalError.textContent = "No phone number selected or available.";
                whatsappModalError.style.display = 'block';
                return;
            }
            if (!messageText || messageText === 'Loading template...' || messageText.startsWith('Error loading') || messageText.startsWith('Select a reason')) {
                whatsappModalError.textContent = "Message preview is not ready or contains an error.";
                whatsappModalError.style.display = 'block';
                return;
            }
            whatsappModalError.style.display = 'none'; // Clear error

            // Store the selected reason's display text for this student
            if (studentId && whatsappReasonSelect.options[whatsappReasonSelect.selectedIndex]) {
                lastWhatsAppReasonForStudent[studentId] = whatsappReasonSelect.options[whatsappReasonSelect.selectedIndex].text;
            }

            const whatsAppUrl = `https://wa.me/${String(selectedPhoneNumber).replace(/[^0-9]/g, '')}?text=${encodeURIComponent(messageText)}`;

            window.open(whatsAppUrl, '_blank');
            if (whatsAppReasonModalInstance) {
                whatsAppReasonModalInstance.hide();
            }
        });
    }

    // Clear modal state when hidden
    if (whatsAppReasonModalElement) {
        whatsAppReasonModalElement.addEventListener('hidden.bs.modal', function () {
            whatsappReasonSelect.innerHTML = '';
            whatsappPhoneNumberSelect.innerHTML = '';
            whatsappPhoneNumberStatic.textContent = '';
            whatsappPhoneNumberStatic.style.display = 'none';
            whatsappPhoneNumberSelect.style.display = 'block'; // Reset to default display
            whatsappMessagePreview.textContent = 'Select a reason to see the message preview.';
            whatsappModalError.style.display = 'none';
            currentModalStudentData = null; // Clear student data
        });
    }


    function updateContactLogReasonFields() {
        const selectedMethod = logMethodSelect.value;
        if (selectedMethod === 'WhatsApp') {
            logReasonSelectContainer.style.display = 'none';
            logReasonInput.style.display = 'block';
        } else { // Non-WhatsApp methods (Call, Email, etc.)
            logReasonSelectContainer.style.display = 'block';
            logReasonInput.style.display = 'none';
            // Ensure a default selection if dropdown is visible and has options
            if (logReasonSelect.options.length > 0 && logReasonSelect.selectedIndex === -1) {
                logReasonSelect.selectedIndex = 0;
            }
        }
    }

    function setupContactLogModal(studentId, defaultOrWhatsAppReason) {
        if (!genericManualReasonsPopulated) {
            GENERIC_CONTACT_REASONS.forEach(reasonText => {
                const option = new Option(reasonText, reasonText);
                logReasonSelect.add(option);
            });
            genericManualReasonsPopulated = true;
        }
        // Always ensure a default is selected if options exist (e.g., first item)
        if (logReasonSelect.options.length > 0) {
            logReasonSelect.selectedIndex = 0;
        }

        // Set initial value for the text reason input (used for WhatsApp or general attention reason)
        logReasonInput.value = defaultOrWhatsAppReason;

        // Set initial visibility of reason fields based on the default method (usually WhatsApp)
        // Ensure logMethodSelect.value is what's expected (e.g. "WhatsApp" if that's the form default)
        // The form reset logic also sets it to WhatsApp, which is good.
        updateContactLogReasonFields();
    }

    if (logMethodSelect) {
        logMethodSelect.addEventListener('change', updateContactLogReasonFields);
    }

    // Event Listener for "Save Log" button in Modal
    const saveLogBtn = document.getElementById('saveContactLogBtn');
    if (saveLogBtn) {
        saveLogBtn.addEventListener('click', function() {
            const studentId = document.getElementById('logStudentId').value;
            const courseId = document.getElementById('logCourseId').value;
            const method = logMethodSelect.value; // Use stored reference
            const notes = document.getElementById('logNotes').value;
            const errorDiv = document.getElementById('contactLogError');
            let reasonForLog;

            if (method === 'WhatsApp') {
                reasonForLog = logReasonInput.value; // Get reason from the text input
            } else {
                reasonForLog = logReasonSelect.value; // Get reason from the dropdown
            }

            if (!reasonForLog) {
                errorDiv.textContent = 'Please select or provide a reason for the contact.';
                errorDiv.style.display = 'block';
                return;
            }

            const logData = {
                student_id: parseInt(studentId),
                course_id: courseId ? parseInt(courseId) : null,
                method: method,
                reason: reasonForLog,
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
    // const contactLogModalElement is already defined above
    if (contactLogModalElement) {
        contactLogModalElement.addEventListener('hidden.bs.modal', function () {
            document.getElementById('contactLogForm').reset(); // Resets select to first option
            document.getElementById('contactLogStudentName').textContent = '';
            document.getElementById('logStudentId').value = '';
            document.getElementById('logCourseId').value = '';
            logReasonInput.value = ''; // Clear text input
            // logReasonSelect.selectedIndex = 0; // Already handled by form.reset()
            // Ensure correct fields are shown/hidden based on default method (WhatsApp)
            logMethodSelect.value = 'WhatsApp'; // Reset method to WhatsApp
            updateContactLogReasonFields(); // Update visibility based on reset method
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