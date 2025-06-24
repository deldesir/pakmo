document.addEventListener('DOMContentLoaded', function() {
    const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');

    // --- Contact Log Report Logic ---
    const contactLogForm = document.getElementById('contactLogReportForm');
    const contactLogStudentId = document.getElementById('contactLogStudentId');
    const contactLogAdminId = document.getElementById('contactLogAdminId');
    const contactLogCourseId = document.getElementById('contactLogCourseId');
    const contactLogStartDate = document.getElementById('contactLogStartDate');
    const contactLogEndDate = document.getElementById('contactLogEndDate');
    const generateContactLogPdfBtn = document.getElementById('generateContactLogPdfBtn');
    const generateContactLogDocxBtn = document.getElementById('generateContactLogDocxBtn');
    const contactLogReportStatus = document.getElementById('contactLogReportStatus');

    function handleGenerateContactLogReport(reportFormat) {
        if (!contactLogReportStatus) return;

        const studentId = contactLogStudentId ? contactLogStudentId.value : null;
        const contactedById = contactLogAdminId ? contactLogAdminId.value : null; // API expects contacted_by_id
        const courseId = contactLogCourseId ? contactLogCourseId.value : null;
        const startDateStr = contactLogStartDate ? contactLogStartDate.value : null;
        const endDateStr = contactLogEndDate ? contactLogEndDate.value : null;

        // Client-side date validation
        if (startDateStr && endDateStr) {
            const startDateObj = new Date(startDateStr);
            const endDateObj = new Date(endDateStr);
            if (startDateObj > endDateObj) {
                contactLogReportStatus.innerHTML = `<div class="alert alert-warning">${contactLogReportStatus.dataset.dateErrorMsg}</div>`;
                return;
            }
        }

        const payload = {
            report_format: reportFormat
        };
        if (studentId) payload.student_id = parseInt(studentId);
        if (contactedById) payload.contacted_by_id = parseInt(contactedById);
        if (courseId) payload.course_id = parseInt(courseId);
        if (startDateStr) payload.start_date = startDateStr; // API expects YYYY-MM-DD
        if (endDateStr) payload.end_date = endDateStr;     // API expects YYYY-MM-DD

        const generatingMsg = contactLogReportStatus.dataset.generatingMsg || 'Generating report, please wait...';
        contactLogReportStatus.innerHTML = `<em>${generatingMsg}</em> <div class="spinner-border spinner-border-sm" role="status"><span class="visually-hidden">Loading...</span></div>`;
        contactLogReportStatus.className = 'alert alert-info mt-3'; // Ensure consistent styling for status

        fetch('/api/v1/reports/contact_log', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify(payload)
        })
        .then(response => {
            if (response.ok) {
                // Try to get filename from Content-Disposition header
                const disposition = response.headers.get('Content-Disposition');
                let filename = `contact_log_report.${reportFormat}`; // Default filename
                if (disposition && disposition.indexOf('attachment') !== -1) {
                    const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
                    const matches = filenameRegex.exec(disposition);
                    if (matches != null && matches[1]) {
                        filename = matches[1].replace(/['"]/g, '');
                    }
                }
                return response.blob().then(blob => ({ blob, filename }));
            } else {
                // Attempt to parse error message from JSON response
                return response.json().then(errData => {
                    const failMsgPattern = contactLogReportStatus.dataset.failMsgPattern || 'Report generation failed with status: {status}';
                    const message = errData.message || failMsgPattern.replace('{status}', response.status);
                    throw new Error(message);
                });
            }
        })
        .then(({ blob, filename }) => {
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            a.remove();
            const successMsgPattern = contactLogReportStatus.dataset.successMsgPattern || 'Report "{filename}" downloaded successfully.';
            contactLogReportStatus.innerHTML = `<div class="alert alert-success">${successMsgPattern.replace('{filename}', filename)}</div>`;
        })
        .catch(error => {
            console.error('Error generating contact log report:', error);
            const errorMsgPattern = contactLogReportStatus.dataset.errorMsgPattern || 'Error: {message}';
            contactLogReportStatus.innerHTML = `<div class="alert alert-danger">${errorMsgPattern.replace('{message}', error.message)}</div>`;
        });
    }

    if (generateContactLogPdfBtn) {
        generateContactLogPdfBtn.addEventListener('click', function() {
            handleGenerateContactLogReport('pdf');
        });
    }

    if (generateContactLogDocxBtn) {
        generateContactLogDocxBtn.addEventListener('click', function() {
            handleGenerateContactLogReport('docx');
        });
    }

    // Add logic for other report types here later

    // --- Student Progress Report Logic ---
    const studentProgressStudentIdSelect = document.getElementById('progressReportStudentId');
    const generateStudentProgressPdfBtn = document.getElementById('generateStudentProgressPdfBtn');
    const generateStudentProgressDocxBtn = document.getElementById('generateStudentProgressDocxBtn');
    const studentProgressReportStatusDiv = document.getElementById('studentProgressReportStatus');

    async function handleGenerateStudentProgressReport(reportFormat) {
        if (!studentProgressStudentIdSelect || !studentProgressReportStatusDiv) {
            console.error("Student progress report form elements not found.");
            return;
        }

        const studentId = studentProgressStudentIdSelect.value;
        if (!studentId) {
            studentProgressReportStatusDiv.textContent = studentProgressReportStatusDiv.dataset.selectStudentMsg || 'Please select a student.';
            studentProgressReportStatusDiv.className = 'alert alert-warning mt-2'; // Added mt-2 for spacing
            return;
        }

        const generatingMsg = studentProgressReportStatusDiv.dataset.generatingMsg || 'Generating report... Please wait.';
        studentProgressReportStatusDiv.innerHTML = `<em>${generatingMsg}</em> <div class="spinner-border spinner-border-sm" role="status"><span class="visually-hidden">Loading...</span></div>`;
        studentProgressReportStatusDiv.className = 'alert alert-info mt-2';

        const payload = { report_format: reportFormat }; // No other payload needed as student_id is in URL

        try {
            const response = await fetch(`/api/v1/reports/student/${studentId}/progress`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify(payload)
            });

            if (response.ok) {
                const blob = await response.blob();
                const filenameHeader = response.headers.get('Content-Disposition');
                let filename = `student_${studentId}_progress_report.${reportFormat}`; // Default
                if (filenameHeader) {
                    const match = filenameHeader.match(/filename="?([^"]+)"?/);
                    if (match && match[1]) filename = match[1];
                }

                const link = document.createElement('a');
                link.href = URL.createObjectURL(blob);
                link.download = filename;
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                URL.revokeObjectURL(link.href);
                const successMsgPattern = studentProgressReportStatusDiv.dataset.successMsgPattern || 'Report downloaded successfully: {filename}';
                studentProgressReportStatusDiv.textContent = successMsgPattern.replace('{filename}', filename);
                studentProgressReportStatusDiv.className = 'alert alert-success mt-2';
            } else {
                const errorData = await response.json().catch(() => ({ message: response.statusText }));
                const failMsgPattern = studentProgressReportStatusDiv.dataset.failMsgPattern || 'Error generating report: {message}';
                studentProgressReportStatusDiv.textContent = failMsgPattern.replace('{message}', errorData.message || response.statusText);
                studentProgressReportStatusDiv.className = 'alert alert-danger mt-2';
            }
        } catch (error) {
            console.error('Error generating student progress report:', error);
            studentProgressReportStatusDiv.textContent = studentProgressReportStatusDiv.dataset.unexpectedErrorMsg || 'An unexpected error occurred while generating the report. Please try again.';
            studentProgressReportStatusDiv.className = 'alert alert-danger mt-2';
        }
    }

    if (generateStudentProgressPdfBtn) {
        generateStudentProgressPdfBtn.addEventListener('click', () => handleGenerateStudentProgressReport('pdf'));
    }
    if (generateStudentProgressDocxBtn) {
        generateStudentProgressDocxBtn.addEventListener('click', () => handleGenerateStudentProgressReport('docx'));
    }

    // --- Course Completion Report Logic ---
    const completionReportCourseIdSelect = document.getElementById('completionReportCourseId');
    const generateCourseCompletionPdfBtn = document.getElementById('generateCourseCompletionPdfBtn');
    const generateCourseCompletionDocxBtn = document.getElementById('generateCourseCompletionDocxBtn');
    const courseCompletionReportStatusDiv = document.getElementById('courseCompletionReportStatus');

    async function handleGenerateCourseCompletionReport(reportFormat) {
        if (!completionReportCourseIdSelect || !courseCompletionReportStatusDiv) {
            console.error("Course completion report form elements not found.");
            return;
        }

        const courseId = completionReportCourseIdSelect.value;
        if (!courseId) {
            courseCompletionReportStatusDiv.textContent = courseCompletionReportStatusDiv.dataset.selectCourseMsg || 'Please select a course.';
            courseCompletionReportStatusDiv.className = 'alert alert-warning mt-2';
            return;
        }

        const generatingMsg = courseCompletionReportStatusDiv.dataset.generatingMsg || 'Generating report... Please wait.';
        courseCompletionReportStatusDiv.innerHTML = `<em>${generatingMsg}</em> <div class="spinner-border spinner-border-sm" role="status"><span class="visually-hidden">Loading...</span></div>`;
        courseCompletionReportStatusDiv.className = 'alert alert-info mt-2';

        const payload = { report_format: reportFormat };

        try {
            const response = await fetch(`/api/v1/reports/course/${courseId}/completions`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify(payload)
            });

            if (response.ok) {
                const blob = await response.blob();
                const filenameHeader = response.headers.get('Content-Disposition');
                let filename = `course_${courseId}_completion_report.${reportFormat}`; // Default
                if (filenameHeader) {
                    const match = filenameHeader.match(/filename="?([^"]+)"?/);
                    if (match && match[1]) filename = match[1];
                }

                const link = document.createElement('a');
                link.href = URL.createObjectURL(blob);
                link.download = filename;
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                URL.revokeObjectURL(link.href);
                const successMsgPattern = courseCompletionReportStatusDiv.dataset.successMsgPattern || 'Report downloaded successfully: {filename}';
                courseCompletionReportStatusDiv.textContent = successMsgPattern.replace('{filename}', filename);
                courseCompletionReportStatusDiv.className = 'alert alert-success mt-2';
            } else {
                const errorData = await response.json().catch(() => ({ message: response.statusText }));
                const failMsgPattern = courseCompletionReportStatusDiv.dataset.failMsgPattern || 'Error generating report: {message}';
                courseCompletionReportStatusDiv.textContent = failMsgPattern.replace('{message}', errorData.message || response.statusText);
                courseCompletionReportStatusDiv.className = 'alert alert-danger mt-2';
            }
        } catch (error) {
            console.error('Error generating course completion report:', error);
            courseCompletionReportStatusDiv.textContent = courseCompletionReportStatusDiv.dataset.unexpectedErrorMsg || 'An unexpected error occurred while generating the report. Please try again.';
            courseCompletionReportStatusDiv.className = 'alert alert-danger mt-2';
        }
    }

    if (generateCourseCompletionPdfBtn) {
        generateCourseCompletionPdfBtn.addEventListener('click', () => handleGenerateCourseCompletionReport('pdf'));
    }
    if (generateCourseCompletionDocxBtn) {
        generateCourseCompletionDocxBtn.addEventListener('click', () => handleGenerateCourseCompletionReport('docx'));
    }

    // --- Department Summary Report Logic ---
    const summaryReportDepartmentIdSelect = document.getElementById('summaryReportDepartmentId');
    const generateDepartmentSummaryPdfBtn = document.getElementById('generateDepartmentSummaryPdfBtn');
    const generateDepartmentSummaryDocxBtn = document.getElementById('generateDepartmentSummaryDocxBtn');
    const departmentSummaryReportStatusDiv = document.getElementById('departmentSummaryReportStatus');

    async function handleGenerateDepartmentSummaryReport(reportFormat) {
        if (!summaryReportDepartmentIdSelect || !departmentSummaryReportStatusDiv) {
            console.error("Department summary report form elements not found.");
            return;
        }

        const departmentId = summaryReportDepartmentIdSelect.value;
        if (!departmentId) {
            departmentSummaryReportStatusDiv.textContent = departmentSummaryReportStatusDiv.dataset.selectDepartmentMsg || 'Please select a department.';
            departmentSummaryReportStatusDiv.className = 'alert alert-warning mt-2';
            return;
        }

        const generatingMsg = departmentSummaryReportStatusDiv.dataset.generatingMsg || 'Generating report... Please wait.';
        departmentSummaryReportStatusDiv.innerHTML = `<em>${generatingMsg}</em> <div class="spinner-border spinner-border-sm" role="status"><span class="visually-hidden">Loading...</span></div>`;
        departmentSummaryReportStatusDiv.className = 'alert alert-info mt-2';

        const payload = { report_format: reportFormat };

        try {
            const response = await fetch(`/api/v1/reports/department/${departmentId}/summary`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify(payload)
            });

            if (response.ok) {
                const blob = await response.blob();
                const filenameHeader = response.headers.get('Content-Disposition');
                let filename = `department_${departmentId}_summary_report.${reportFormat}`; // Default
                if (filenameHeader) {
                    const match = filenameHeader.match(/filename="?([^"]+)"?/);
                    if (match && match[1]) filename = match[1];
                }

                const link = document.createElement('a');
                link.href = URL.createObjectURL(blob);
                link.download = filename;
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                URL.revokeObjectURL(link.href);
                const successMsgPattern = departmentSummaryReportStatusDiv.dataset.successMsgPattern || 'Report downloaded successfully: {filename}';
                departmentSummaryReportStatusDiv.textContent = successMsgPattern.replace('{filename}', filename);
                departmentSummaryReportStatusDiv.className = 'alert alert-success mt-2';
            } else {
                const errorData = await response.json().catch(() => ({ message: response.statusText }));
                const failMsgPattern = departmentSummaryReportStatusDiv.dataset.failMsgPattern || 'Error generating report: {message}';
                departmentSummaryReportStatusDiv.textContent = failMsgPattern.replace('{message}', errorData.message || response.statusText);
                departmentSummaryReportStatusDiv.className = 'alert alert-danger mt-2';
            }
        } catch (error) {
            console.error('Error generating department summary report:', error);
            departmentSummaryReportStatusDiv.textContent = departmentSummaryReportStatusDiv.dataset.unexpectedErrorMsg || 'An unexpected error occurred while generating the report. Please try again.';
            departmentSummaryReportStatusDiv.className = 'alert alert-danger mt-2';
        }
    }

    if (generateDepartmentSummaryPdfBtn) {
        generateDepartmentSummaryPdfBtn.addEventListener('click', () => handleGenerateDepartmentSummaryReport('pdf'));
    }
    if (generateDepartmentSummaryDocxBtn) {
        generateDepartmentSummaryDocxBtn.addEventListener('click', () => handleGenerateDepartmentSummaryReport('docx'));
    }

});
