document.addEventListener('DOMContentLoaded', function() {
    if (typeof APP_STUDENT_ID === 'undefined') {
        console.error('Student ID (APP_STUDENT_ID) is not defined.');
        return;
    }

    const studentId = APP_STUDENT_ID;
    const studentFirstName = typeof APP_STUDENT_FIRST_NAME !== 'undefined' ? APP_STUDENT_FIRST_NAME : 'Student';
    const studentPhoneNumberGlobal = typeof APP_STUDENT_PHONE_NUMBER !== 'undefined' ? APP_STUDENT_PHONE_NUMBER : null;

    // --- Fetch Full Student Details and WhatsApp Template ---
    async function initializeDashboard() {
        try {
            // Fetch student details
            const studentResponse = await fetch(`/api/v1/students/${studentId}`);
            if (!studentResponse.ok) {
                throw new Error(`HTTP error! status: ${studentResponse.status} for student details`);
            }
            const data = await studentResponse.json();

            // Fetch WhatsApp template
            let whatsAppTemplateText = "Hi {{student_name}}, this is a message regarding your courses. How can we assist you today?"; // Ultimate fallback
            const configuredTemplateKey = 'student_dashboard_whatsapp_default_template_name';
            const conventionalTemplateName = 'student_dashboard_whatsapp'; // Conventional fallback name

            async function getTemplate() {
                try { // 1. Try fetching configured template name from settings
                    const settingResponse = await fetch(`/api/v1/settings/${configuredTemplateKey}`);
                    if (settingResponse.ok) {
                        const settingData = await settingResponse.json();
                        if (settingData.value) { // settingData.value is the template *name*
                            const nameFromSettings = settingData.value;
                            try { // 1a. Try fetching template content by name from settings
                                const templateResponse = await fetch(`/api/v1/message_templates/${nameFromSettings}`);
                                if (templateResponse.ok) {
                                    const templateData = await templateResponse.json();
                                    if (templateData.template_text) {
                                        console.log(`Using template '${nameFromSettings}' (from settings) for Student Dashboard.`);
                                        return templateData.template_text;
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
                            console.log(`Using conventional template '${conventionalTemplateName}' for Student Dashboard.`);
                            return templateData.template_text;
                        }
                    }
                } catch (e) { console.error(`Error fetching conventional template '${conventionalTemplateName}':`, e); }

                console.log("Using hardcoded JS default message for Student Dashboard.");
                return whatsAppTemplateText; // Return ultimate JS fallback
            }

            whatsAppTemplateText = await getTemplate(); // Get the template text


            // Populate Student Info
            const emailSpan = document.getElementById('studentEmail')?.querySelector('span');
            if (emailSpan) emailSpan.textContent = data.email || 'N/A';

            const deptSpan = document.getElementById('studentDepartment')?.querySelector('span');
            if (deptSpan) deptSpan.textContent = data.department || 'N/A';

            // Generic phone display (can be removed if per-number display is enough)
            const phoneSpan = document.getElementById('studentPhone')?.querySelector('span');
            if (phoneSpan) {
                if (data.phone_number) phoneSpan.textContent = data.phone_number;
                else if (data.professional_phone_number) phoneSpan.textContent = data.professional_phone_number + " (Prof.)";
                else phoneSpan.textContent = 'N/A';
            }

            // Contact Action Buttons Setup
            const personalPhone = data.phone_number;
            const profPhone = data.professional_phone_number;

            const callActionsContainer = document.getElementById('callActionsContainer');
            const whatsappActionsContainer = document.getElementById('whatsappActionsContainer');
            const noContactMessageDiv = document.getElementById('noContactNumbersMessage');

            const personalPhoneInfoDiv = document.getElementById('personalPhoneNumberInfo');
            const personalPhoneNumberText = document.getElementById('personalPhoneNumberText');
            const profPhoneNumberInfoDiv = document.getElementById('professionalPhoneNumberInfo');
            const professionalPhoneNumberText = document.getElementById('professionalPhoneNumberText');

            let hasAnyPhoneNumber = false;

            if(personalPhoneInfoDiv && personalPhoneNumberText && personalPhone){
                personalPhoneNumberText.textContent = personalPhone;
                personalPhoneInfoDiv.style.display = 'block';
                hasAnyPhoneNumber = true;
            }
            if(profPhoneNumberInfoDiv && professionalPhoneNumberText && profPhone){
                professionalPhoneNumberText.textContent = profPhone;
                profPhoneNumberInfoDiv.style.display = 'block';
                hasAnyPhoneNumber = true;
            }


            function generateActionMessage() {
                return whatsAppTemplateText
                    .replace(/{{student_name}}/g, studentFirstName)
                    .replace(/{{course_name}}/g, '') // No specific course context for this page's general contact
                    .replace(/{{admin_name}}/g, '');
            }
            const baseMessageEncoded = encodeURIComponent(generateActionMessage());

            if (personalPhone && profPhone) {
                callActionsContainer.innerHTML = `
                    <div class="btn-group btn-group-sm">
                        <button type="button" class="btn btn-info dropdown-toggle" data-bs-toggle="dropdown" aria-expanded="false">
                            <i class="fas fa-phone"></i> Call Student
                        </button>
                        <ul class="dropdown-menu">
                            <li><a class="dropdown-item" href="tel:${String(personalPhone).replace(/[^0-9+]/g, '')}">Personal: ${personalPhone}</a></li>
                            <li><a class="dropdown-item" href="tel:${String(profPhone).replace(/[^0-9+]/g, '')}">Professional: ${profPhone}</a></li>
                        </ul>
                    </div>`;
                whatsappActionsContainer.innerHTML = `
                    <div class="btn-group btn-group-sm">
                        <button type="button" class="btn btn-success dropdown-toggle" data-bs-toggle="dropdown" aria-expanded="false">
                            <i class="fab fa-whatsapp"></i> WhatsApp
                        </button>
                        <ul class="dropdown-menu">
                            <li><a class="dropdown-item" href="https://wa.me/${String(personalPhone).replace(/[^0-9]/g, '')}?text=${baseMessageEncoded}" target="_blank">Personal: ${personalPhone}</a></li>
                            <li><a class="dropdown-item" href="https://wa.me/${String(profPhone).replace(/[^0-9]/g, '')}?text=${baseMessageEncoded}" target="_blank">Professional: ${profPhone}</a></li>
                        </ul>
                    </div>`;
            } else if (personalPhone) {
                callActionsContainer.innerHTML = `<a href="tel:${String(personalPhone).replace(/[^0-9+]/g, '')}" class="btn btn-sm btn-info"><i class="fas fa-phone"></i> Call Personal</a>`;
                whatsappActionsContainer.innerHTML = `<a href="https://wa.me/${String(personalPhone).replace(/[^0-9]/g, '')}?text=${baseMessageEncoded}" class="btn btn-sm btn-success" target="_blank"><i class="fab fa-whatsapp"></i> WhatsApp Personal</a>`;
            } else if (profPhone) {
                callActionsContainer.innerHTML = `<a href="tel:${String(profPhone).replace(/[^0-9+]/g, '')}" class="btn btn-sm btn-info"><i class="fas fa-phone"></i> Call Professional</a>`;
                whatsappActionsContainer.innerHTML = `<a href="https://wa.me/${String(profPhone).replace(/[^0-9]/g, '')}?text=${baseMessageEncoded}" class="btn btn-sm btn-success" target="_blank"><i class="fab fa-whatsapp"></i> WhatsApp Professional</a>`;
            } else {
                if (noContactMessageDiv) noContactMessageDiv.style.display = 'block';
                // Clear any button containers if necessary, or hide them
                callActionsContainer.innerHTML = '';
                whatsappActionsContainer.innerHTML = '';
            }

            // Render Enrollments
            const enrollmentsContainer = document.getElementById('enrollmentsContainer');
            if (!enrollmentsContainer) {
                console.error('Enrollments container not found.');
                // If this critical element is missing, further rendering might not make sense.
                // Consider how to handle this - perhaps an early return or specific error display.
            } else { // Only proceed if container exists
                if (!data.enrollments || data.enrollments.length === 0) {
                    enrollmentsContainer.innerHTML = '<p>No enrollments found for this student.</p>';
                } else {
                    let enrollmentsHtml = '<div class="list-group">';
                    data.enrollments.forEach(enrollment => {
                        enrollmentsHtml += `
                            <div class="list-group-item list-group-item-action flex-column align-items-start mb-2">
                                <div class="d-flex w-100 justify-content-between">
                                    <h5 class="mb-1">${enrollment.course_name || 'N/A'} (${enrollment.category || 'N/A'})</h5>
                                    <small title="Enrollment Date">Enrolled: ${enrollment.enrollment_date ? new Date(enrollment.enrollment_date).toLocaleDateString() : 'N/A'}</small>
                                </div>
                                <p class="mb-1">
                                    <strong>Status:</strong> ${enrollment.status || 'N/A'} |
                                    <strong>Progress:</strong> ${enrollment.progress_percentage !== undefined ? enrollment.progress_percentage + '%' : 'N/A'}
                                </p>
                                <p class="mb-1">
                                    <strong>Last Activity:</strong> ${enrollment.last_activity_date ? new Date(enrollment.last_activity_date).toLocaleDateString() : 'N/A'} |
                                    <strong>Activity Gap:</strong> ${enrollment.activity_gap !== null ? enrollment.activity_gap + ' days' : 'N/A'}
                                </p>
                                <p class="mb-1">
                                    <strong>Activities:</strong> ${enrollment.completed_activities_in_course} / ${enrollment.total_activities_in_course} completed
                                </p>
                                <small>Course ID: ${enrollment.course_id} | Enrollment ID: ${enrollment.enrollment_id}</small>
                                <div class="progress mt-2" style="height: 5px;">
                                     <div class="progress-bar ${enrollment.status === 'Completed' ? 'bg-success' : (enrollment.status === 'Inactive' ? 'bg-warning' : 'bg-info')}"
                                          role="progressbar"
                                          style="width: ${enrollment.progress_percentage || 0}%;"
                                          aria-valuenow="${enrollment.progress_percentage || 0}"
                                          aria-valuemin="0"
                                          aria-valuemax="100">
                                    </div>
                                </div>
                            </div>`;
                    });
                    enrollmentsHtml += '</div>';
                    enrollmentsContainer.innerHTML = enrollmentsHtml;
                }
            }
        // End of the main try block
        } catch (error) {
            // This catch block now handles errors from fetching student details OR subsequent processing
            console.error('Error during dashboard initialization:', error);
            const mainContainer = document.querySelector('.container-fluid h1');
            if (mainContainer) {
                const errorMsg = document.createElement('p');
                errorMsg.className = 'alert alert-danger';
                errorMsg.textContent = `Error loading student dashboard: ${error.message}. Please try again later.`;
                mainContainer.parentNode.insertBefore(errorMsg, mainContainer.nextSibling);
            }
            // Also update specific sections if they exist
            const enrollmentsContainer = document.getElementById('enrollmentsContainer');
            if(enrollmentsContainer) enrollmentsContainer.innerHTML = `<p class="alert alert-warning">Could not load enrollment data due to an error.</p>`;

            const emailSpan = document.getElementById('studentEmail')?.querySelector('span');
            if (emailSpan) emailSpan.textContent = 'Error';
            const deptSpan = document.getElementById('studentDepartment')?.querySelector('span');
            if (deptSpan) deptSpan.textContent = 'Error';
            const phoneSpan = document.getElementById('studentPhone')?.querySelector('span');
            if (phoneSpan) phoneSpan.textContent = 'Error';
        }
    }

    // Call the initialization function
    initializeDashboard();
});
