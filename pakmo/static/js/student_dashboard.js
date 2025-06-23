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
            try {
                const templateResponse = await fetch('/api/v1/message_templates/student_dashboard_whatsapp');
                if (templateResponse.ok) {
                    const templateData = await templateResponse.json();
                    if (templateData.template_text) {
                        whatsAppTemplateText = templateData.template_text;
                    }
                } else {
                    console.warn("Failed to fetch 'student_dashboard_whatsapp' template, using default.");
                }
            } catch (templateError) {
                console.error("Error fetching WhatsApp template:", templateError, "Using default.");
            }

            // Populate Student Info
            const emailSpan = document.getElementById('studentEmail')?.querySelector('span');
            if (emailSpan) emailSpan.textContent = data.email || 'N/A';

            const deptSpan = document.getElementById('studentDepartment')?.querySelector('span');
            if (deptSpan) deptSpan.textContent = data.department || 'N/A';

            const phoneSpan = document.getElementById('studentPhone')?.querySelector('span');
            const currentPhoneNumber = data.phone_number || studentPhoneNumberGlobal;
            if (phoneSpan) phoneSpan.textContent = currentPhoneNumber || 'N/A';

            // Setup WhatsApp Button
            const whatsappBtn = document.getElementById('whatsappContactBtn');
            if (whatsappBtn && currentPhoneNumber) {
                const cleanedPhoneNumber = currentPhoneNumber.replace(/[^0-9]/g, '');
                if (cleanedPhoneNumber) {
                    // Populate template
                    let message = whatsAppTemplateText
                        .replace(/{{student_name}}/g, studentFirstName) // studentFirstName is already escaped if from template, or safe if hardcoded
                        .replace(/{{course_name}}/g, '') // No specific course context here, so remove or leave empty
                        .replace(/{{admin_name}}/g, '');    // Placeholder for admin name if needed

                    const encodedMessage = encodeURIComponent(message);
                    whatsappBtn.href = `https://wa.me/${cleanedPhoneNumber}?text=${encodedMessage}`;
                    whatsappBtn.style.display = 'inline-block';
                } else {
                    whatsappBtn.textContent = 'Invalid Phone';
                    whatsappBtn.classList.remove('btn-success');
                    whatsappBtn.classList.add('btn-secondary');
                    whatsappBtn.style.display = 'inline-block';
                    whatsappBtn.href = '#';
                    whatsappBtn.onclick = (e) => e.preventDefault();
                }
            } else if (whatsappBtn) {
                 whatsappBtn.textContent = 'No Phone Available';
                 whatsappBtn.classList.remove('btn-success');
                 whatsappBtn.classList.add('btn-secondary');
                 whatsappBtn.style.display = 'inline-block';
                 whatsappBtn.href = '#';
                 whatsappBtn.onclick = (e) => e.preventDefault();
            }

            // Render Enrollments
            const enrollmentsContainer = document.getElementById('enrollmentsContainer');
            if (!enrollmentsContainer) {
                console.error('Enrollments container not found.');
                return;
            }

            if (!data.enrollments || data.enrollments.length === 0) {
                enrollmentsContainer.innerHTML = '<p>No enrollments found for this student.</p>';
                return;
            }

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

        })
        .catch(error => {
            console.error('Error fetching student details:', error);
            const mainContainer = document.querySelector('.container-fluid h1');
            if (mainContainer) {
                const errorMsg = document.createElement('p');
                errorMsg.className = 'alert alert-danger';
                errorMsg.textContent = `Error loading student details: ${error.message}. Please try again later.`;
                mainContainer.parentNode.insertBefore(errorMsg, mainContainer.nextSibling);
            }
            const enrollmentsContainer = document.getElementById('enrollmentsContainer');
            if(enrollmentsContainer) enrollmentsContainer.innerHTML = `<p class="alert alert-warning">Could not load enrollment data: ${error.message}</p>`;
        });
});
