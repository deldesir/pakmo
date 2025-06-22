document.addEventListener('DOMContentLoaded', function() {
    const studentsContainer = document.getElementById('actionNeededStudentsContainer');
    if (!studentsContainer) {
        console.error('actionNeededStudentsContainer not found.');
        return;
    }

    // For V1, hardcode filter criteria. Future: get from UI.
    const minActivityGap = 30; // Default to 30 days

    // Initial message
    studentsContainer.innerHTML = `<p><em>Fetching students with an activity gap of ${minActivityGap} days or more...</em></p>`;

    // Fetch students who have at least one enrollment with the specified minimum activity gap.
    // The current API /api/v1/students?min_activity_gap=X returns users, but not *which* enrollment has the gap.
    // So, we will fetch these users, then for each user, fetch their full details to find the specific enrollments.
    fetch(`/api/v1/students?min_activity_gap=${minActivityGap}`)
        .then(response => {
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            return response.json();
        })
        .then(studentsWithGap => {
            if (!studentsWithGap || studentsWithGap.length === 0) {
                studentsContainer.innerHTML = `<p>No students currently need action based on an activity gap of ${minActivityGap} days or more.</p>`;
                return;
            }

            studentsContainer.innerHTML = ''; // Clear loading message
            const studentPromises = studentsWithGap.map(studentSummary =>
                fetch(`/api/v1/students/${studentSummary.id}`).then(res => {
                    if (!res.ok) {
                        console.warn(`Could not fetch details for student ${studentSummary.id}. Status: ${res.status}`);
                        return null; // Return null for failed fetches to handle gracefully
                    }
                    return res.json();
                })
            );

            Promise.all(studentPromises)
                .then(detailedStudents => {
                    let contentHtml = '<div class="list-group">';
                    let foundActionableStudent = false;

                    detailedStudents.filter(s => s !== null).forEach(studentDetail => {
                        if (studentDetail && studentDetail.enrollments) {
                            studentDetail.enrollments.forEach(enrollment => {
                                if (enrollment.activity_gap !== null && enrollment.activity_gap >= minActivityGap) {
                                    foundActionableStudent = true;
                                    const studentFirstName = studentDetail.first_name || 'Student';
                                    const courseName = enrollment.course_name || 'N/A Course';
                                    let whatsappButtonHtml = `<button class="btn btn-sm btn-secondary" disabled title="No phone number">WhatsApp</button>`;
                                    if (studentDetail.phone_number) {
                                        const cleanedPhoneNumber = studentDetail.phone_number.replace(/[^0-9]/g, '');
                                        if (cleanedPhoneNumber) {
                                            const message = `Hi ${studentFirstName}, checking in on your progress for the course "${courseName}". It seems there's been a gap in activity. Let me know if you need any help!`;
                                            const encodedMessage = encodeURIComponent(message);
                                            const whatsappUrl = `https://wa.me/${cleanedPhoneNumber}?text=${encodedMessage}`;
                                            whatsappButtonHtml = `<a href="${whatsappUrl}" class="btn btn-sm btn-success" target="_blank" title="Send WhatsApp to ${studentDetail.full_name}">WhatsApp</a>`;
                                        } else {
                                            whatsappButtonHtml = `<button class="btn btn-sm btn-secondary" disabled title="Invalid phone format">WhatsApp</button>`;
                                        }
                                    }

                                    contentHtml += `
                                        <div class="list-group-item list-group-item-action flex-column align-items-start mb-2">
                                            <div class="d-flex w-100 justify-content-between">
                                                <h5 class="mb-1">${studentDetail.full_name}</h5>
                                                <small>Activity Gap: ${enrollment.activity_gap} days</small>
                                            </div>
                                            <p class="mb-1">
                                                <strong>Course:</strong> ${courseName} (ID: ${enrollment.course_id})<br>
                                                <strong>Status:</strong> ${enrollment.status} |
                                                <strong>Progress:</strong> ${enrollment.progress_percentage}% <br>
                                                <strong>Last Activity:</strong> ${enrollment.last_activity_date ? new Date(enrollment.last_activity_date).toLocaleDateString() : 'N/A'}
                                            </p>
                                            <div class="mt-2">
                                                ${whatsappButtonHtml}
                                                <a href="/dashboard/student/${studentDetail.id}" class="btn btn-sm btn-info ms-1">View Details</a>
                                                <button class="btn btn-sm btn-outline-primary log-contact-btn ms-1"
                                                        data-student-id="${studentDetail.id}"
                                                        data-student-name="${studentDetail.full_name}"
                                                        data-course-id="${enrollment.course_id}"
                                                        data-reason="Activity Gap (${enrollment.activity_gap} days in ${enrollment.course_name})">
                                                    Log Contact
                                                </button>
                                            </div>
                                            ${renderLastContact(studentDetail.contact_history)}
                                        </div>`;
                                }
                            });
                        }
                    });

                    if (!foundActionableStudent) {
                        contentHtml += "<p>All students initially flagged have recent activity upon closer inspection, or no specific enrollments matching the gap criteria were found after fetching details.</p>";
                    }
                    contentHtml += '</div>';
                    studentsContainer.innerHTML = contentHtml;
                })
                .catch(error => {
                    console.error('Error fetching detailed student data:', error);
                    studentsContainer.innerHTML = `<p class="alert alert-danger">Error loading detailed student information: ${error.message}</p>`;
                });
        })
        .catch(error => {
            console.error('Error fetching students with activity gap:', error);
            studentsContainer.innerHTML = `<p class="alert alert-danger">Could not load student data: ${error.message}</p>`;
        });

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
