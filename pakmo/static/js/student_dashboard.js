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
            let whatsAppTemplateText = "Hi {{student_name}}, this is a message regarding your courses. How can we assist you today?"; // Default fallback
            const defaultTemplateNameKey = 'student_dashboard_whatsapp_default_template_name';

            try {
                const settingResponse = await fetch(`/api/v1/settings/${defaultTemplateNameKey}`);
                if (settingResponse.ok) {
                    const settingData = await settingResponse.json();
                    if (settingData.value) { // settingData.value is the template *name*
                        const configuredTemplateName = settingData.value;
                        try {
                            const templateResponse = await fetch(`/api/v1/message_templates/${configuredTemplateName}`);
                            if (templateResponse.ok) {
                                const templateData = await templateResponse.json();
                                if (templateData.template_text) {
                                    whatsAppTemplateText = templateData.template_text;
                                    console.log(`Using configured template '${configuredTemplateName}' for Student Dashboard.`);
                                } else {
                                    console.warn(`Configured template '${configuredTemplateName}' has no text, using default.`);
                                }
                            } else {
                                console.warn(`Failed to fetch configured template '${configuredTemplateName}' (status: ${templateResponse.status}), using default.`);
                            }
                        } catch (templateFetchError) {
                            console.error(`Error fetching configured template '${configuredTemplateName}':`, templateFetchError, "Using default.");
                        }
                    } else {
                        console.log(`No default template configured for '${defaultTemplateNameKey}', using system default message.`);
                    }
                } else {
                    console.warn(`Failed to fetch setting for '${defaultTemplateNameKey}' (status: ${settingResponse.status}), using system default message.`);
                }
            } catch (settingError) {
                console.error(`Error fetching setting for '${defaultTemplateNameKey}':`, settingError, "Using system default message.");
            }

            // Populate Student Info
            const emailSpan = document.getElementById('studentEmail')?.querySelector('span');
            if (emailSpan) emailSpan.textContent = data.email || 'N/A';

            const deptSpan = document.getElementById('studentDepartment')?.querySelector('span');
            if (deptSpan) deptSpan.textContent = data.department || 'N/A';

            const phoneSpan = document.getElementById('studentPhone')?.querySelector('span');
            const currentPhoneNumber = data.phone_number || studentPhoneNumberGlobal;
            if (phoneSpan) phoneSpan.textContent = currentPhoneNumber || 'N/A';

            // Setup WhatsApp Button & Call Button
            const whatsappBtn = document.getElementById('whatsappContactBtn');
            const callBtn = document.getElementById('callContactBtn');

            if (currentPhoneNumber) {
                const cleanedPhoneNumberForTel = String(currentPhoneNumber).replace(/[^0-9+]/g, ''); // Allow + for tel:
                const cleanedPhoneNumberForWhatsApp = String(currentPhoneNumber).replace(/[^0-9]/g, ''); // WhatsApp stricter

                if (callBtn) {
                    if (cleanedPhoneNumberForTel) {
                        callBtn.href = `tel:${cleanedPhoneNumberForTel}`;
                        callBtn.style.display = 'inline-block';
                    } else {
                        callBtn.textContent = 'Invalid Phone for Call';
                        callBtn.classList.remove('btn-info');
                        callBtn.classList.add('btn-secondary');
                        callBtn.style.display = 'inline-block';
                        callBtn.href = '#';
                        callBtn.onclick = (e) => e.preventDefault();
                    }
                }

                if (whatsappBtn) {
                    if (cleanedPhoneNumberForWhatsApp) {
                        let message = whatsAppTemplateText
                            .replace(/{{student_name}}/g, studentFirstName)
                            .replace(/{{course_name}}/g, '')
                            .replace(/{{admin_name}}/g, '');
                        const encodedMessage = encodeURIComponent(message);
                        whatsappBtn.href = `https://wa.me/${cleanedPhoneNumberForWhatsApp}?text=${encodedMessage}`;
                        whatsappBtn.style.display = 'inline-block';
                    } else {
                        whatsappBtn.textContent = 'Invalid Phone for WhatsApp';
                        whatsappBtn.classList.remove('btn-success');
                        whatsappBtn.classList.add('btn-secondary');
                        whatsappBtn.style.display = 'inline-block';
                        whatsappBtn.href = '#';
                        whatsappBtn.onclick = (e) => e.preventDefault();
                    }
                }
            } else { // No phone number at all
                if (callBtn) {
                    callBtn.textContent = 'No Phone Available';
                    callBtn.classList.remove('btn-info');
                    callBtn.classList.add('btn-secondary');
                    callBtn.style.display = 'inline-block';
                    callBtn.href = '#';
                    callBtn.onclick = (e) => e.preventDefault();
                }
                if (whatsappBtn) {
                    whatsappBtn.textContent = 'No Phone Available';
                    whatsappBtn.classList.remove('btn-success');
                    whatsappBtn.classList.add('btn-secondary');
                    whatsappBtn.style.display = 'inline-block';
                    whatsappBtn.href = '#';
                    whatsappBtn.onclick = (e) => e.preventDefault();
                }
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
