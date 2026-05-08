/**
 * Job Lists JavaScript Functions
 * This file contains all the JavaScript functionality for the job lists page
 */

// Global variables
let currentDeleteTarget = null;
let currentBulkDeleteTargets = [];
let currentSort = { field: '', direction: 'asc' };

// Get language prefix from meta tag
function getLanguagePrefix() {
    const metaTag = document.querySelector('meta[name="language-prefix"]');
    return metaTag ? metaTag.getAttribute('content') : '';
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeJobLists();
});

/**
 * Initialize job lists functionality
 */
function initializeJobLists() {
    setupSelectAllOverride();
    setupKeyboardShortcuts();
    initializeSorting();
    setupDiagnosticClickHandlers();
    
    // Add multiple delayed checks to ensure the selection state is properly initialized
    setTimeout(refreshCheckboxState, 100);
    setTimeout(refreshCheckboxState, 500);
    setTimeout(refreshCheckboxState, 1000);
}

/**
 * Set up the select all checkbox override
 */
function setupSelectAllOverride() {
    const selectAllCheckbox = document.getElementById('selectAll');

    if (selectAllCheckbox) {
        console.log('🔧 Setting up direct override for select all checkbox');

        // Override with direct manipulation
        selectAllCheckbox.addEventListener('click', function(e) {
            // This will trigger BEFORE the checkbox state changes
            console.log('Select all checkbox clicked - current state:', this.checked);

            // Get the new state - this is the current visual state of the checkbox
            // We use this.checked directly, not the inverted value
            const willBeChecked = this.checked;

            // Allow the default action to continue
            setTimeout(() => {
                console.log('Running direct override with state:', willBeChecked);

                // Get all job checkboxes
                const jobCheckboxes = document.querySelectorAll('.job-checkbox');

                // Update all checkboxes
                jobCheckboxes.forEach(cb => {
                    cb.checked = willBeChecked;
                });

                // Update count
                const selectedCount = document.getElementById('selectedCount');
                if (selectedCount) {
                    const count = willBeChecked ? jobCheckboxes.length : 0;
                    selectedCount.textContent = `${count} selected`;
                    console.log(`Count updated to: ${count}`);
                }

                // Update bulk delete button
                const bulkDeleteBtn = document.getElementById('bulkDeleteBtn');
                if (bulkDeleteBtn) {
                    if (willBeChecked && jobCheckboxes.length > 0) {
                        bulkDeleteBtn.disabled = false;
                        bulkDeleteBtn.classList.remove('bg-gray-400');
                        bulkDeleteBtn.classList.add('bg-red-600');
                        bulkDeleteBtn.title = `Delete Selected (${jobCheckboxes.length})`;
                    } else {
                        bulkDeleteBtn.disabled = true;
                        bulkDeleteBtn.classList.remove('bg-red-600');
                        bulkDeleteBtn.classList.add('bg-gray-400');
                        bulkDeleteBtn.title = 'Delete Selected';
                    }
                }

                // Highlight rows
                document.querySelectorAll('.job-row').forEach(row => {
                    if (willBeChecked) {
                        row.classList.add('bg-blue-50', 'border-l-4', 'border-l-blue-500');
                    } else {
                        row.classList.remove('bg-blue-50', 'border-l-4', 'border-l-blue-500');
                    }
                });
            }, 0);
        }, true); // Using capture phase to ensure this runs before other handlers

        console.log('✅ Direct override for select all checkbox complete');
    }
}

/**
 * Set up keyboard shortcuts
 */
function setupKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Delete key shortcut for bulk delete
        if (e.key === 'Delete') {
            const checkboxes = document.querySelectorAll('.job-checkbox:checked');
            if (checkboxes.length > 0) {
                bulkDeleteJobs();
            }
        }
    });
}

/**
 * Set up diagnostic click handlers
 */
function setupDiagnosticClickHandlers() {
    // Add click handler directly to job checkboxes to log when they're clicked
    document.querySelectorAll('.job-checkbox').forEach((checkbox, index) => {
        checkbox.addEventListener('click', function() {
            console.log(`Job checkbox #${index} clicked - will be ${!this.checked ? 'checked' : 'unchecked'} after event completes`);
            
            // Add a delayed check to see if the state change completed properly
            setTimeout(() => {
                console.log(`Job checkbox #${index} state after click: ${this.checked ? 'checked' : 'unchecked'}`);
                
                // Count all checked boxes
                const checkedCount = document.querySelectorAll('.job-checkbox:checked').length;
                console.log(`Total checked boxes after click: ${checkedCount}`);
                
                // Force update of selected count and button state
                const selectedCount = document.getElementById('selectedCount');
                if (selectedCount) {
                    selectedCount.textContent = `${checkedCount} selected`;
                    console.log(`Updated selection count to: ${checkedCount}`);
                }
                
                // Update bulk delete button directly
                const bulkDeleteBtn = document.getElementById('bulkDeleteBtn');
                if (bulkDeleteBtn) {
                    if (checkedCount > 0) {
                        bulkDeleteBtn.disabled = false;
                        bulkDeleteBtn.classList.remove('bg-gray-400');
                        bulkDeleteBtn.classList.add('bg-red-600');
                        console.log('Enabled bulk delete button');
                    } else {
                        bulkDeleteBtn.disabled = true;
                        bulkDeleteBtn.classList.add('bg-gray-400');
                        bulkDeleteBtn.classList.remove('bg-red-600');
                        console.log('Disabled bulk delete button');
                    }
                }
            }, 50);
        });
    });
}

/**
 * Initialize sorting functionality
 */
function initializeSorting() {
    const params = new URLSearchParams(window.location.search);
    const sortBy = params.get('sort') || '';
    const sortDirection = params.get('direction') || 'asc';

    if (sortBy) {
        currentSort = { field: sortBy, direction: sortDirection };
        updateSortIcons(sortBy, sortDirection);
    }
    
    // Add event delegation for sorting
    document.addEventListener('click', function(e) {
        // Check if clicked element is a sortable header or its child
        const sortableHeader = e.target.closest('.sortable-header');
        if (sortableHeader) {
            const field = sortableHeader.getAttribute('data-sort-field');
            if (field) {
                sortTable(field);
            }
        }
    });
}

// ==================== CHECKBOX FUNCTIONS ====================

/**
 * Simple function to toggle all checkboxes
 */
function toggleAllCheckboxes(source) {
    var checkboxes = document.querySelectorAll('input[name="job_ids"]');
    for (var i = 0; i < checkboxes.length; i++) {
        checkboxes[i].checked = source.checked;
    }
}

/**
 * Force select/deselect all checkboxes
 */
function forceSelectAll(select) {
    console.log(`Force selecting all checkboxes: ${select}`);
    const selectAllCheckbox = document.getElementById('selectAll');
    const jobCheckboxes = document.querySelectorAll('.job-checkbox');
    const selectedCount = document.getElementById('selectedCount');
    const bulkDeleteBtn = document.getElementById('bulkDeleteBtn');

    // Update select all checkbox
    if (selectAllCheckbox) {
        selectAllCheckbox.checked = select;
    }

    // Update all job checkboxes to match the select all checkbox
    jobCheckboxes.forEach(checkbox => {
        checkbox.checked = select;
    });

    // Update selection count directly
    if (selectedCount) {
        const count = select ? jobCheckboxes.length : 0;
        selectedCount.textContent = `${count} selected`;
        console.log(`Force updated selection count: ${count}`);
    }

    // Update bulk delete button state
    if (bulkDeleteBtn) {
        if (select && jobCheckboxes.length > 0) {
            bulkDeleteBtn.disabled = false;
            bulkDeleteBtn.classList.remove('bg-gray-400');
            bulkDeleteBtn.classList.add('bg-red-600');
            bulkDeleteBtn.title = `Delete Selected (${jobCheckboxes.length})`;
        } else {
            bulkDeleteBtn.disabled = true;
            bulkDeleteBtn.classList.remove('bg-red-600');
            bulkDeleteBtn.classList.add('bg-gray-400');
            bulkDeleteBtn.title = 'Delete Selected';
        }
    }

    // Update row highlighting
    document.querySelectorAll('.job-row').forEach(row => {
        if (select) {
            row.classList.add('bg-blue-50', 'border-l-4', 'border-l-blue-500');
        } else {
            row.classList.remove('bg-blue-50', 'border-l-4', 'border-l-blue-500');
        }
    });

    return `${select ? 'Selected' : 'Deselected'} all ${jobCheckboxes.length} jobs`;
}

/**
 * Update bulk delete button state
 */
function updateBulkDeleteButton() {
    const checkboxes = document.querySelectorAll('.job-checkbox:checked');
    const bulkDeleteBtn = document.getElementById('bulkDeleteBtn');
    const selectedCount = document.getElementById('selectedCount');

    if (selectedCount) {
        selectedCount.textContent = `${checkboxes.length} selected`;
    }

    if (bulkDeleteBtn) {
        if (checkboxes.length > 0) {
            bulkDeleteBtn.disabled = false;
            bulkDeleteBtn.classList.remove('bg-gray-400');
            bulkDeleteBtn.classList.add('bg-red-600');
            bulkDeleteBtn.title = `Delete Selected (${checkboxes.length})`;
        } else {
            bulkDeleteBtn.disabled = true;
            bulkDeleteBtn.classList.remove('bg-red-600');
            bulkDeleteBtn.classList.add('bg-gray-400');
            bulkDeleteBtn.title = 'Delete Selected';
        }
    }

    // Highlight selected rows
    highlightSelectedRows();
}

/**
 * Highlight selected rows
 */
function highlightSelectedRows() {
    // Remove highlighting from all rows first
    document.querySelectorAll('.job-row').forEach(row => {
        row.classList.remove('bg-blue-50', 'border-l-4', 'border-l-blue-500');
    });

    // Add highlighting to selected rows
    const checkboxes = document.querySelectorAll('.job-checkbox:checked');
    checkboxes.forEach(checkbox => {
        const row = checkbox.closest('.job-row');
        if (row) {
            row.classList.add('bg-blue-50', 'border-l-4', 'border-l-blue-500');
        }
    });
}

/**
 * Refresh checkbox state and count
 */
function refreshCheckboxState() {
    const jobCheckboxes = document.querySelectorAll('.job-checkbox');
    const checkedBoxes = document.querySelectorAll('.job-checkbox:checked');
    const selectAllCheckbox = document.getElementById('selectAll');

    // Force direct count update in case event listeners aren't firing properly
    const selectedCount = document.getElementById('selectedCount');
    if (selectedCount) {
        selectedCount.textContent = `${checkedBoxes.length} selected`;
        console.log(`Force-updated selection count: ${checkedBoxes.length}`);
    }

    console.log(`Refreshing checkbox state: ${checkedBoxes.length} out of ${jobCheckboxes.length} checked`);

    // Update select all checkbox state
    if (selectAllCheckbox) {
        if (jobCheckboxes.length > 0 && checkedBoxes.length === jobCheckboxes.length) {
            selectAllCheckbox.checked = true;
            selectAllCheckbox.indeterminate = false;
        } else if (checkedBoxes.length > 0) {
            selectAllCheckbox.checked = false;
            selectAllCheckbox.indeterminate = true;
        } else {
            selectAllCheckbox.checked = false;
            selectAllCheckbox.indeterminate = false;
        }
    }

    // Update UI state
    updateBulkDeleteButton();
    highlightSelectedRows();
}

// ==================== DELETE FUNCTIONS ====================

/**
 * Simple function to submit the bulk delete form
 */
function submitBulkDelete() {
    var checkboxes = document.querySelectorAll('input[name="job_ids"]:checked');
    if (checkboxes.length === 0) {
        alert('Please select at least one job to delete');
        return false;
    }
    
    if (confirm('Are you sure you want to delete ' + checkboxes.length + ' selected job(s)?')) {
        document.getElementById('bulkDeleteForm').submit();
    }
}

/**
 * Function to submit the bulk mark completed form
 */
function submitBulkMarkCompleted() {
    var checkboxes = document.querySelectorAll('input[name="job_ids"]:checked');
    if (checkboxes.length === 0) {
        alert('Please select at least one job to mark as completed');
        return false;
    }
    
    if (confirm('Are you sure you want to mark ' + checkboxes.length + ' selected job(s) as completed?')) {
        // Create a form dynamically to submit the request
        var form = document.createElement('form');
        form.method = 'POST';
        form.action = getLanguagePrefix() + '/jobs/bulk-mark-completed/';
        
        // Add CSRF token
        var csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;
        var csrfInput = document.createElement('input');
        csrfInput.type = 'hidden';
        csrfInput.name = 'csrfmiddlewaretoken';
        csrfInput.value = csrfToken;
        form.appendChild(csrfInput);
        
        // Add selected job IDs
        checkboxes.forEach(function(checkbox) {
            var input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'job_ids';
            input.value = checkbox.value;
            form.appendChild(input);
        });
        
        // Submit the form
        document.body.appendChild(form);
        form.submit();
    }
}

/**
 * Direct bulk delete jobs function
 */
function bulkDeleteJobsDirect() {
    console.log("Direct bulk delete jobs called");
    
    // Get selected job IDs
    const selectedJobs = Array.from(document.querySelectorAll('.job-checkbox:checked')).map(cb => ({
        id: cb.value,
        jobNo: cb.dataset.jobNo || 'Unknown Job',
        partyName: cb.dataset.partyName || 'Unknown Party'
    }));
    
    if (selectedJobs.length === 0) {
        alert('Please select at least one job to delete');
        return;
    }
    
    // Store targets for confirmation
    currentBulkDeleteTargets = selectedJobs;
    
    // Show confirmation modal
    showBulkDeleteConfirmation(selectedJobs.length);
}

/**
 * Show bulk delete confirmation
 */
function showBulkDeleteConfirmation(count) {
    const modalContent = `
        <div class="text-center">
            <i class="fas fa-exclamation-triangle text-red-500 text-4xl mb-4"></i>
            <h4 class="text-lg font-bold text-gray-900 mb-3">Delete Selected Jobs</h4>
            <div class="bg-red-50 border-l-4 border-red-500 p-4 mb-4">
                <p class="text-gray-700 mb-2">Are you sure you want to delete <strong class="text-red-600">${count}</strong> selected job(s)?</p>
                <p class="text-sm text-gray-600">This action will move the jobs to the recycle bin.</p>
            </div>
            <p class="text-xs text-gray-500 mb-2">You can restore these jobs from the recycle bin if needed.</p>
        </div>
    `;
    
    document.getElementById('bulkDeleteModalContent').innerHTML = modalContent;
    document.getElementById('bulkDeleteConfirmationModal').classList.remove('hidden');
}

/**
 * Perform bulk delete directly
 */
function performBulkDeleteDirect() {
    // Get job IDs from the global variable
    const jobIds = currentBulkDeleteTargets.map(item => item.id);
    
    // Validate we have job IDs
    if (!jobIds || jobIds.length === 0) {
        console.error('No job IDs provided for bulk delete');
        showMessage('No jobs selected for deletion', 'error');
        return;
    }
    
    console.log('Performing bulk delete for job IDs:', jobIds);
    
    // Show loading state on confirmation button
    const confirmButton = document.getElementById('confirmBulkDeleteBtn');
    const originalButtonText = confirmButton.innerHTML;
    confirmButton.disabled = true;
    confirmButton.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i> Deleting...';
    
    // Add overlay to prevent multiple clicks
    document.getElementById('bulkDeleteConfirmationModal').classList.add('processing');
    
    // Make API request to delete the jobs
    // Create form data
    const formData = new FormData();
    jobIds.forEach(id => formData.append('job_ids', id));
    const csrfToken = getCsrfToken();
    formData.append('csrfmiddlewaretoken', csrfToken);
    
    // Log the data being sent
    console.log('Sending bulk delete request with job IDs:', jobIds);
    console.log('CSRF Token:', csrfToken);
    for (let pair of formData.entries()) {
        console.log(pair[0] + ': ' + pair[1]);
    }
    
    // Validate CSRF token
    if (!csrfToken) {
        console.error('CSRF token is missing');
        showMessage('Security token missing. Please refresh the page and try again.', 'error');
        resetBulkDeleteButton(confirmButton, originalButtonText);
        return;
    }

    fetch(getLanguagePrefix() + '/jobs/bulk-delete-jobs/', {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
        },
        credentials: 'include',
    })
    .then(response => {
        // Log the response status
        console.log('Bulk delete response status:', response.status);
        
        // Always try to parse as JSON first
        return response.text().then(text => {
            console.log('Bulk delete response text:', text.substring(0, 500));
            // Check if response is JSON
            try {
                const jsonData = JSON.parse(text);
                if (!response.ok && !jsonData.success) {
                    throw new Error(jsonData.message || `Server responded with status: ${response.status}`);
                }
                return jsonData;
            } catch (e) {
                // If not JSON, it's probably HTML error page
                if (text.startsWith('<')) {
                    console.error('Server returned HTML instead of JSON');
                    throw new Error(`Server error (${response.status}): An unexpected error occurred. Please check server logs.`);
                } else {
                    throw new Error(`Server responded with status: ${response.status} - ${text}`);
                }
            }
        });
    })
    .then(data => {
        if (data.success) {
            // Close modal
            closeBulkDeleteModal();
            
            // Show success message
            showMessage(data.message || 'Jobs moved to recycle bin successfully', 'success');
            
            // Visually fade out the deleted rows before page reload
            jobIds.forEach(jobId => {
                const deletedRow = document.querySelector(`.job-row[data-job-id="${jobId}"]`);
                if (deletedRow) {
                    deletedRow.style.transition = 'opacity 0.5s, transform 0.5s';
                    deletedRow.style.opacity = '0';
                    deletedRow.style.transform = 'translateX(20px)';
                }
            });
            
            // Reload page after a short delay
            setTimeout(() => location.reload(), 1000);
        } else {
            // Reset button state
            confirmButton.disabled = false;
            confirmButton.innerHTML = originalButtonText;
            document.getElementById('bulkDeleteConfirmationModal').classList.remove('processing');
            
            // Show error message
            showMessage(data.message || 'Error deleting jobs', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        
        // Reset button state
        confirmButton.disabled = false;
        confirmButton.innerHTML = originalButtonText;
        document.getElementById('bulkDeleteConfirmationModal').classList.remove('processing');
        
        // Show error message with more details
        showMessage(`Error deleting jobs: ${error.message || 'Unknown error'}`, 'error');
    });
}

/**
 * Bulk delete jobs
 */
function bulkDeleteJobs() {
    // Get selected job IDs
    const selectedJobs = Array.from(document.querySelectorAll('.job-checkbox:checked')).map(cb => ({
        id: cb.value,
        jobNo: cb.dataset.jobNo || 'Unknown Job',
        partyName: cb.dataset.partyName || 'Unknown Party'
    }));
    
    if (selectedJobs.length === 0) {
        alert('Please select at least one job to delete');
        return;
    }
    
    // Store targets for confirmation
    currentBulkDeleteTargets = selectedJobs;
    
    // Show confirmation modal
    showBulkDeleteConfirmation(selectedJobs.length);
}

/**
 * Close bulk delete modal
 */
function closeBulkDeleteModal() {
    document.getElementById('bulkDeleteConfirmationModal').classList.add('hidden');
    currentBulkDeleteTargets = [];
}

/**
 * Perform bulk delete
 */
function performBulkDelete() {
    // Get selected job IDs
    const selectedJobs = Array.from(document.querySelectorAll('.job-checkbox:checked')).map(cb => cb.value);
    
    if (selectedJobs.length === 0) {
        alert('Please select at least one job to delete');
        return;
    }
    
    // Show loading state on confirmation button
    const confirmButton = document.getElementById('confirmBulkDeleteBtn');
    const originalButtonText = confirmButton.innerHTML;
    confirmButton.disabled = true;
    confirmButton.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i> Deleting...';
    
    // Add overlay to prevent multiple clicks
    document.getElementById('bulkDeleteConfirmationModal').classList.add('processing');
    
    // Make API request to delete the jobs
    // Create form data
    const formData = new FormData();
    selectedJobs.forEach(id => formData.append('job_ids', id));
    const csrfToken = getCsrfToken();
    formData.append('csrfmiddlewaretoken', csrfToken);
    
    // Log the data being sent
    console.log('Sending bulk delete request with job IDs:', selectedJobs);
    console.log('CSRF Token:', csrfToken);
    for (let pair of formData.entries()) {
        console.log(pair[0] + ': ' + pair[1]);
    }

    fetch(getLanguagePrefix() + '/jobs/bulk-delete-jobs/', {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
        },
        credentials: 'include',
    })
    .then(response => {
        // Always try to parse as JSON first
        return response.text().then(text => {
            console.log('Bulk delete response text:', text.substring(0, 500));
            // Check if response is JSON
            try {
                const jsonData = JSON.parse(text);
                if (!response.ok && !jsonData.success) {
                    throw new Error(jsonData.message || `Server responded with status: ${response.status}`);
                }
                return jsonData;
            } catch (e) {
                // If not JSON, it's probably HTML error page
                if (text.startsWith('<')) {
                    console.error('Server returned HTML instead of JSON');
                    throw new Error(`Server error (${response.status}): An unexpected error occurred. Please check server logs.`);
                } else {
                    throw new Error(`Server responded with status: ${response.status} - ${text}`);
                }
            }
        });
    })
    .then(data => {
        if (data.success) {
            // Close modal
            closeBulkDeleteModal();
            
            // Show success message
            showMessage(data.message || 'Jobs moved to recycle bin successfully', 'success');
            
            // Visually fade out the deleted rows before page reload
            selectedJobs.forEach(jobId => {
                const deletedRow = document.querySelector(`.job-row[data-job-id="${jobId}"]`);
                if (deletedRow) {
                    deletedRow.style.transition = 'opacity 0.5s, transform 0.5s';
                    deletedRow.style.opacity = '0';
                    deletedRow.style.transform = 'translateX(20px)';
                }
            });
            
            // Reload page after a short delay
            setTimeout(() => location.reload(), 1000);
        } else {
            // Reset button state
            confirmButton.disabled = false;
            confirmButton.innerHTML = originalButtonText;
            document.getElementById('bulkDeleteConfirmationModal').classList.remove('processing');
            
            // Show error message
            showMessage(data.message || 'Error deleting jobs', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        
        // Reset button state
        confirmButton.disabled = false;
        confirmButton.innerHTML = originalButtonText;
        document.getElementById('bulkDeleteConfirmationModal').classList.remove('processing');
        
        // Show error message with more details
        showMessage(`Error deleting jobs: ${error.message || 'Unknown error'}`, 'error');
    });
}

/**
 * Show delete confirmation modal with enhanced UI
 */
function deleteJob(jobId, jobNo, partyName) {
    // Store target for deletion
    currentDeleteTarget = { id: jobId, jobNo: jobNo, partyName: partyName };

    // Create enhanced modal content with more information
    const modalContent = `
        <div class="text-center">
            <i class="fas fa-exclamation-triangle text-red-500 text-4xl mb-4"></i>
            <h4 class="text-lg font-bold text-gray-900 mb-3">Delete Job</h4>
            <div class="bg-red-50 border-l-4 border-red-500 p-4 mb-4">
                <p class="text-gray-700 mb-2">Are you sure you want to delete job <strong class="text-red-600">${jobNo}</strong> for <strong>${partyName}</strong>?</p>
                <p class="text-sm text-gray-600">This action will move the job to the recycle bin.</p>
            </div>
            <p class="text-xs text-gray-500 mb-2">You can restore this job from the recycle bin if needed.</p>
        </div>
    `;

    // Update modal content and show modal
    document.getElementById('deleteModalContent').innerHTML = modalContent;
    document.getElementById('deleteConfirmationModal').classList.remove('hidden');

    // Focus on cancel button for better keyboard navigation
    setTimeout(() => {
        const cancelButton = document.querySelector('#deleteConfirmationModal button:first-of-type');
        if (cancelButton) cancelButton.focus();
    }, 100);
}

/**
 * Close delete modal
 */
function closeDeleteModal() {
    document.getElementById('deleteConfirmationModal').classList.add('hidden');
    currentDeleteTarget = null;
}

/**
 * Perform actual deletion with improved error handling and loading state
 */
function performDelete(jobId) {
    // Show loading state on confirmation button
    const confirmButton = document.getElementById('confirmDeleteBtn');
    const originalButtonText = confirmButton.innerHTML;
    confirmButton.disabled = true;
    confirmButton.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i> Deleting...';

    // Add overlay to prevent multiple clicks
    document.getElementById('deleteConfirmationModal').classList.add('processing');

    // Make API request to delete the job
    // Create form data
    const formData = new FormData();
    formData.append('csrfmiddlewaretoken', getCsrfToken());

    fetch(getLanguagePrefix() + `/jobs/delete-job/${jobId}/`, {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
        },
        credentials: 'include',
    })
    .then(response => {
        // Check if response is OK (status 200-299)
        if (!response.ok) {
            // Try to get error details from response
            return response.text().then(text => {
                // Check if response is JSON
                try {
                    const jsonData = JSON.parse(text);
                    throw new Error(jsonData.message || `Server responded with status: ${response.status}`);
                } catch (e) {
                    // If not JSON, it's probably HTML error page
                    if (text.startsWith('<')) {
                        throw new Error(`Server error (${response.status}): Please check server logs`);
                    } else {
                        throw new Error(`Server responded with status: ${response.status} - ${text}`);
                    }
                }
            });
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            // Close modal
            closeDeleteModal();

            // Show success message
            showMessage(data.message || 'Job moved to recycle bin successfully', 'success');

            // Visually fade out the deleted row before page reload
            const deletedRow = document.querySelector(`.job-row[data-job-id="${jobId}"]`);
            if (deletedRow) {
                deletedRow.style.transition = 'opacity 0.5s, transform 0.5s';
                deletedRow.style.opacity = '0';
                deletedRow.style.transform = 'translateX(20px)';
            }

            // Reload page after a short delay
            setTimeout(() => location.reload(), 1000);
        } else {
            // Reset button state
            confirmButton.disabled = false;
            confirmButton.innerHTML = originalButtonText;
            document.getElementById('deleteConfirmationModal').classList.remove('processing');

            // Show error message
            showMessage(data.message || 'Error deleting job', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);

        // Reset button state
        confirmButton.disabled = false;
        confirmButton.innerHTML = originalButtonText;
        document.getElementById('deleteConfirmationModal').classList.remove('processing');

        // Show error message with more details
        showMessage(`Error deleting job: ${error.message || 'Unknown error'}`, 'error');
    });
}

// ==================== VIEW FUNCTIONS ====================

/**
 * Edit job function
 */
function editJob(jobId) {
    window.location.href = `/jobs/edit-job/${jobId}/`;
}

/**
 * View job details
 */
function viewJobDetails(jobId) {
    // Show loading indicator
    const modal = document.getElementById('jobDetailsModal');
    const content = document.getElementById('jobDetailsContent');
    content.innerHTML = '<div class="text-center py-8"><i class="fas fa-spinner fa-spin text-2xl text-[#9966CC]"></i><p class="mt-2">Loading job details...</p></div>';
    modal.classList.remove('hidden');

    // Fetch job details
    fetch(getLanguagePrefix() + `/jobs/job-details/${jobId}/`, {
        method: 'GET',
        headers: {
            'X-CSRFToken': getCsrfToken(),
            'X-Requested-With': 'XMLHttpRequest',
        },
        credentials: 'include',
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            content.innerHTML = data.html;
        } else {
            content.innerHTML = '<div class="text-center py-8 text-red-600"><i class="fas fa-exclamation-circle text-2xl"></i><p class="mt-2">Error loading job details</p></div>';
        }
    })
    .catch(error => {
        console.error('Error:', error);
        content.innerHTML = '<div class="text-center py-8 text-red-600"><i class="fas fa-exclamation-circle text-2xl"></i><p class="mt-2">Error loading job details</p></div>';
    });
}

/**
 * Close job details modal
 */
function closeJobDetailsModal() {
    document.getElementById('jobDetailsModal').classList.add('hidden');
    document.getElementById('jobDetailsContent').innerHTML = '';
}

// ==================== EXPORT FUNCTIONS ====================

/**
 * Export to PDF function
 */
function exportToPDF() {
    const selectedJobs = Array.from(document.querySelectorAll('.job-checkbox:checked')).map(cb => cb.value);

    // Get current filter parameters
    const params = new URLSearchParams(window.location.search);

    // Add selected job IDs if any
    if (selectedJobs.length > 0) {
        selectedJobs.forEach(id => params.append('selected_jobs', id));
    }

    // Create export URL
    const exportUrl = getLanguagePrefix() + `/jobs/export-pdf/?${params.toString()}`;

    // Show loading indicator
    const btn = document.querySelector('button[onclick="exportToPDF()"]');
    if (btn) {
        const originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Generating PDF...';
        btn.disabled = true;

        // Download PDF
        fetch(exportUrl, {
            method: 'GET',
            headers: {
                'X-CSRFToken': getCsrfToken(),
            },
            credentials: 'include',
        })
        .then(response => {
            if (response.ok) {
                return response.blob();
            }
            throw new Error('Failed to generate PDF');
        })
        .then(blob => {
            // Create download link
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `job-lists-${new Date().toISOString().split('T')[0]}.pdf`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);

            // Reset button
            btn.innerHTML = originalText;
            btn.disabled = false;
        })
        .catch(error => {
            console.error('Export error:', error);
            alert('Failed to export PDF. Please try again.');

            // Reset button
            btn.innerHTML = originalText;
            btn.disabled = false;
        });
    }
}

/**
 * Export to Excel function
 */
function exportToExcel() {
    const selectedJobs = Array.from(document.querySelectorAll('.job-checkbox:checked')).map(cb => cb.value);

    // Get current filter parameters
    const params = new URLSearchParams(window.location.search);

    // Add selected job IDs if any
    if (selectedJobs.length > 0) {
        selectedJobs.forEach(id => params.append('selected_jobs', id));
    }

    // Create export URL
    const exportUrl = getLanguagePrefix() + `/jobs/export-excel/?${params.toString()}`;

    // Show loading indicator
    const btn = document.querySelector('button[onclick="exportToExcel()"]');
    if (btn) {
        const originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Generating Excel...';
        btn.disabled = true;

        // Download Excel
        fetch(exportUrl, {
            method: 'GET',
            headers: {
                'X-CSRFToken': getCsrfToken(),
            },
            credentials: 'include',
        })
        .then(response => {
            if (response.ok) {
                return response.blob();
            }
            throw new Error('Failed to generate Excel');
        })
        .then(blob => {
            // Create download link
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `job-lists-${new Date().toISOString().split('T')[0]}.xlsx`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);

            // Reset button
            btn.innerHTML = originalText;
            btn.disabled = false;
        })
        .catch(error => {
            console.error('Export error:', error);
            alert('Failed to export Excel. Please try again.');

            // Reset button
            btn.innerHTML = originalText;
            btn.disabled = false;
        });
    }
}

// ==================== UTILITY FUNCTIONS ====================

/**
 * Reset bulk delete button state
 */
function resetBulkDeleteButton(button, originalText) {
    if (button) {
        button.disabled = false;
        button.innerHTML = originalText;
    }
    const modal = document.getElementById('bulkDeleteConfirmationModal');
    if (modal) {
        modal.classList.remove('processing');
    }
}

/**
 * Get CSRF token
 */
function getCsrfToken() {
    // Try multiple methods to get CSRF token
    
    // Method 1: Look for hidden input with csrfmiddlewaretoken
    const csrfInput = document.querySelector('input[name=csrfmiddlewaretoken]');
    if (csrfInput) {
        console.log('CSRF token found in input field:', csrfInput.value);
        return csrfInput.value;
    }
    
    // Method 2: Look for meta tag
    const metaTag = document.querySelector('meta[name=csrf-token]');
    if (metaTag) {
        console.log('CSRF token found in meta tag:', metaTag.getAttribute('content'));
        return metaTag.getAttribute('content');
    }
    
    // Method 3: Look in cookies
    const cookies = document.cookie.split(';');
    for (let cookie of cookies) {
        const [name, value] = cookie.trim().split('=');
        if (name === 'csrftoken') {
            console.log('CSRF token found in cookie:', value);
            return value;
        }
    }
    
    console.error('CSRF token not found!');
    return '';
}

/**
 * Show message function
 */
function showMessage(message, type) {
    // Create message element
    const messageElement = document.createElement('div');
    messageElement.className = `fixed top-4 right-4 px-6 py-4 rounded-lg shadow-lg z-50 transform transition-all duration-300 ${
        type === 'success' ? 'bg-green-500 text-white' : 'bg-red-500 text-white'
    }`;
    messageElement.innerHTML = `
        <div class="flex items-center">
            <i class="fas ${type === 'success' ? 'fa-check-circle' : 'fa-exclamation-circle'} mr-2"></i>
            <span>${message}</span>
        </div>
    `;

    // Add to document
    document.body.appendChild(messageElement);

    // Remove after 3 seconds
    setTimeout(() => {
        messageElement.classList.add('opacity-0', 'translate-x-full');
        setTimeout(() => {
            if (messageElement.parentNode) {
                messageElement.parentNode.removeChild(messageElement);
            }
        }, 300);
    }, 3000);
}

/**
 * Sort table function
 */
function sortTable(field) {
    // Toggle direction if same field, otherwise start with asc
    if (currentSort.field === field) {
        currentSort.direction = currentSort.direction === 'asc' ? 'desc' : 'asc';
    } else {
        currentSort.direction = 'asc';
    }
    currentSort.field = field;

    // Update arrow icons
    updateSortIcons(field, currentSort.direction);

    // Get current URL parameters
    const params = new URLSearchParams(window.location.search);

    // Update sort parameters (matching backend parameter names)
    params.set('sort', field);
    params.set('direction', currentSort.direction);

    // Redirect to sorted URL
    window.location.search = params.toString();
}

/**
 * Update sort icons with improved visual indicators
 */
function updateSortIcons(activeField, direction) {
    // Reset all icons to default sort
    document.querySelectorAll('.sort-icon').forEach(icon => {
        icon.className = 'fas fa-sort text-gray-400 sort-icon';
    });

    // Update active field icon
    const activeIcon = document.getElementById(`sort-${activeField}`);
    if (activeIcon) {
        if (direction === 'asc') {
            activeIcon.className = 'fas fa-sort-up text-primary sort-icon';
        } else {
            activeIcon.className = 'fas fa-sort-down text-primary sort-icon';
        }
    }
}

/**
 * Toggle payment status function
 */
function togglePaymentStatus(jobId, jobNo, partyName) {
    // Show confirmation dialog
    if (!confirm(`Mark job ${jobNo} for ${partyName} as received?`)) {
        return;
    }
    
    // Show loading state
    const buttons = document.querySelectorAll(`.job-row[data-job-id="${jobId}"] button`);
    buttons.forEach(btn => {
        btn.disabled = true;
    });
    
    // Make API request to update payment status
    // Create form data
    const formData = new FormData();
    formData.append('csrfmiddlewaretoken', getCsrfToken());

    fetch(getLanguagePrefix() + `/jobs/toggle-payment-status/${jobId}/`, {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
        },
        credentials: 'include',
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`Server responded with status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            // Show success message
            showMessage('Payment status updated successfully', 'success');
            
            // Reload page to reflect changes
            setTimeout(() => location.reload(), 1000);
        } else {
            // Show error message
            showMessage(data.message || 'Error updating payment status', 'error');
            
            // Re-enable buttons
            buttons.forEach(btn => {
                btn.disabled = false;
            });
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showMessage(`Error updating payment status: ${error.message || 'Unknown error'}`, 'error');
        
        // Re-enable buttons
        buttons.forEach(btn => {
            btn.disabled = false;
        });
    });
}

// ==================== DEBUG FUNCTIONS ====================

/**
 * Emergency fix: Global function that can be called from console
 */
window.emergencyFixJobSelection = function() {
    console.log('💥 EMERGENCY FIX: Running manual selection fix...');

    // Get all the necessary elements
    const selectAllCheckbox = document.getElementById('selectAll');
    const jobCheckboxes = document.querySelectorAll('.job-checkbox');
    const selectedCount = document.getElementById('selectedCount');
    const bulkDeleteBtn = document.getElementById('bulkDeleteBtn');

    // Fix based on the current state
    if (selectAllCheckbox && selectAllCheckbox.checked) {
        // Force select all jobs
        jobCheckboxes.forEach(cb => cb.checked = true);

        // Update the count
        if (selectedCount) {
            selectedCount.textContent = `${jobCheckboxes.length} selected`;
        }

        // Enable the delete button
        if (bulkDeleteBtn) {
            bulkDeleteBtn.disabled = false;
            bulkDeleteBtn.classList.remove('bg-gray-400');
            bulkDeleteBtn.classList.add('bg-red-600');
        }

        // Highlight all rows
        document.querySelectorAll('.job-row').forEach(row => {
            row.classList.add('bg-blue-50', 'border-l-4', 'border-l-blue-500');
        });

        return `Selected all ${jobCheckboxes.length} jobs and updated count`;
    } else {
        // Try to count checked boxes
        const checkedBoxes = document.querySelectorAll('.job-checkbox:checked');

        if (checkedBoxes.length > 0) {
            // Update the count
            if (selectedCount) {
                selectedCount.textContent = `${checkedBoxes.length} selected`;
            }

            // Enable the delete button
            if (bulkDeleteBtn) {
                bulkDeleteBtn.disabled = false;
                bulkDeleteBtn.classList.remove('bg-gray-400');
                bulkDeleteBtn.classList.add('bg-red-600');
            }

            return `Updated count to show ${checkedBoxes.length} selected jobs`;
        } else if (jobCheckboxes.length > 0) {
            // No boxes checked - ask if user wants to select all
            if (confirm('No jobs are currently selected. Do you want to select all jobs?')) {
                // Select all jobs
                if (selectAllCheckbox) {
                    selectAllCheckbox.checked = true;
                }

                jobCheckboxes.forEach(cb => cb.checked = true);

                // Update the count
                if (selectedCount) {
                    selectedCount.textContent = `${jobCheckboxes.length} selected`;
                }

                // Enable the delete button
                if (bulkDeleteBtn) {
                    bulkDeleteBtn.disabled = false;
                    bulkDeleteBtn.classList.remove('bg-gray-400');
                    bulkDeleteBtn.classList.add('bg-red-600');
                }

                // Highlight all rows
                document.querySelectorAll('.job-row').forEach(row => {
                    row.classList.add('bg-blue-50', 'border-l-4', 'border-l-blue-500');
                });

                return `Selected all ${jobCheckboxes.length} jobs and updated count`;
            } else {
                return 'No action taken';
            }
        }
    }

    return 'No jobs found on this page';
};

/**
 * Critical fix: Direct, standalone function to fix checkbox selection count
 */
(function() {
    // Run immediately and also after a slight delay to ensure DOM is loaded
    function fixSelectionCount() {
        console.log('🔧 Running emergency checkbox selection count fix...');

        // Get all the necessary elements
        const selectAllCheckbox = document.getElementById('selectAll');
        const jobCheckboxes = document.querySelectorAll('.job-checkbox');
        const selectedCount = document.getElementById('selectedCount');
        const bulkDeleteBtn = document.getElementById('bulkDeleteBtn');

        // Log current state
        console.log(`Select All checkbox: ${selectAllCheckbox ? (selectAllCheckbox.checked ? 'CHECKED' : 'unchecked') : 'not found'}`);
        console.log(`Job checkboxes: ${jobCheckboxes.length} total`);
        console.log(`Selected count element: ${selectedCount ? selectedCount.textContent : 'not found'}`);

        // Fix based on select all state
        if (selectAllCheckbox && selectAllCheckbox.checked) {
            // If the main checkbox is checked, all jobs should be selected
            console.log('Select All is checked - selecting all jobs and updating count');

            // Select all job checkboxes
            jobCheckboxes.forEach(checkbox => {
                checkbox.checked = true;
            });

            // Update count display
            if (selectedCount) {
                selectedCount.textContent = `${jobCheckboxes.length} selected`;
                console.log(`Count updated to: ${jobCheckboxes.length} selected`);
            }

            // Update delete button
            if (bulkDeleteBtn && jobCheckboxes.length > 0) {
                bulkDeleteBtn.disabled = false;
                bulkDeleteBtn.classList.remove('bg-gray-400');
                bulkDeleteBtn.classList.add('bg-red-600');
                bulkDeleteBtn.title = `Delete Selected (${jobCheckboxes.length})`;
            }

            // Highlight rows
            document.querySelectorAll('.job-row').forEach(row => {
                row.classList.add('bg-blue-50', 'border-l-4', 'border-l-blue-500');
            });
        } else {
            // Check if all individual checkboxes are checked
            const checkedBoxes = document.querySelectorAll('.job-checkbox:checked');
            if (checkedBoxes.length > 0) {
                console.log(`Found ${checkedBoxes.length} checked boxes - updating count`);

                // Update count display
                if (selectedCount) {
                    selectedCount.textContent = `${checkedBoxes.length} selected`;
                    console.log(`Count updated to: ${checkedBoxes.length} selected`);
                }

                // Update delete button
                if (bulkDeleteBtn) {
                    bulkDeleteBtn.disabled = false;
                    bulkDeleteBtn.classList.remove('bg-gray-400');
                    bulkDeleteBtn.classList.add('bg-red-600');
                    bulkDeleteBtn.title = `Delete Selected (${checkedBoxes.length})`;
                }
            }
        }

        console.log('✅ Emergency checkbox fix completed');
    }

    // Run immediately and after DOM is fully loaded
    fixSelectionCount();

    // Also run when DOM is loaded, window is loaded, and after a delay
    document.addEventListener('DOMContentLoaded', fixSelectionCount);
    window.addEventListener('load', fixSelectionCount);
    setTimeout(fixSelectionCount, 1000);
})();

/**
 * Debug function to test checkbox functionality
 */
function testCheckboxes(fix = false) {
    const jobCheckboxes = document.querySelectorAll('.job-checkbox');
    const checkedBoxes = document.querySelectorAll('.job-checkbox:checked');
    const selectAllCheckbox = document.getElementById('selectAll');
    const selectedCount = document.getElementById('selectedCount');

    console.log('------- CHECKBOX DEBUG INFO -------');
    console.log(`Total checkboxes: ${jobCheckboxes.length}`);
    console.log(`Checked checkboxes: ${checkedBoxes.length}`);
    console.log(`Select All state: ${selectAllCheckbox ? (selectAllCheckbox.checked ? 'checked' : (selectAllCheckbox.indeterminate ? 'indeterminate' : 'unchecked')) : 'not found'}`);
    console.log(`Selected count display: ${selectedCount ? selectedCount.textContent : 'not found'}`);

    // Detect mismatch between actual selection and displayed count
    const countMismatch = selectedCount && selectedCount.textContent !== `${checkedBoxes.length} selected`;
    console.log(`Count mismatch detected: ${countMismatch}`);

    // If fix is requested or there's a count mismatch
    if (fix || countMismatch) {
        console.log('Attempting to fix issues...');
        if (selectAllCheckbox && selectAllCheckbox.checked) {
            // If select all is checked, force selection of all checkboxes
            console.log('Select All is checked - ensuring all checkboxes are selected');
            forceSelectAll(true);
        } else if (checkedBoxes.length === jobCheckboxes.length) {
            // If all checkboxes are checked but select all isn't
            console.log('All checkboxes selected - updating Select All checkbox');
            if (selectAllCheckbox) selectAllCheckbox.checked = true;
            updateBulkDeleteButton();
        } else if (countMismatch) {
            // Just update the count if there's a mismatch
            if (selectedCount) {
                selectedCount.textContent = `${checkedBoxes.length} selected`;
                console.log(`Fixed count display: ${checkedBoxes.length} selected`);
            }
            updateBulkDeleteButton();
        }
    }

    // Force refresh of UI state
    refreshCheckboxState();
    console.log('UI state refreshed, check if count updated');
    console.log('-----------------------------------');

    return `${checkedBoxes.length} of ${jobCheckboxes.length} checkboxes selected${countMismatch ? ' (count mismatch fixed)' : ''}`;
}

/**
 * Debug utility for directly troubleshooting selection issues from console
 */
function fixCheckboxSelection() {
    const selectAllCheckbox = document.getElementById('selectAll');
    const jobCheckboxes = document.querySelectorAll('.job-checkbox');
    const checkedBoxes = document.querySelectorAll('.job-checkbox:checked');

    console.log('============= CHECKBOX DIAGNOSTICS =============');
    console.log(`Total job checkboxes: ${jobCheckboxes.length}`);
    console.log(`Currently checked boxes: ${checkedBoxes.length}`);
    console.log(`Select All checkbox state: ${selectAllCheckbox ? (selectAllCheckbox.checked ? 'checked' : 'unchecked') : 'not found'}`);

    // Check if visual selection matches actual selection
    const hasHighlightedRows = document.querySelectorAll('.job-row.bg-blue-50').length;
    console.log(`Highlighted rows: ${hasHighlightedRows}`);

    // Attempt fix based on select all state
    if (selectAllCheckbox && selectAllCheckbox.checked) {
        console.log('Select All is checked - forcing selection of all checkboxes');
        forceSelectAll(true);
        return 'Fixed: Select All was checked, forced selection of all checkboxes';
    }
    else if (checkedBoxes.length === jobCheckboxes.length) {
        console.log('All checkboxes are checked but Select All may not be - fixing Select All');
        if (selectAllCheckbox) selectAllCheckbox.checked = true;
        updateBulkDeleteButton();
        return 'Fixed: All boxes were checked, updated Select All and count';
    }
    else if (checkedBoxes.length > 0) {
        console.log('Some checkboxes are checked - updating selection display');
        updateBulkDeleteButton();
        return `Updated selection count to show ${checkedBoxes.length} selected`;
    }

    return 'No issues detected or fixed';
}

/**
 * Emergency function to force enable bulk delete button
 */
function forceEnableBulkDelete() {
    const checkboxes = document.querySelectorAll('.job-checkbox:checked');
    const bulkDeleteBtn = document.getElementById('bulkDeleteBtn');
    const selectedCount = document.getElementById('selectedCount');
    
    if (checkboxes.length > 0) {
        console.log(`🔧 EMERGENCY FIX: Forcing bulk delete button enabled for ${checkboxes.length} selected items`);
        
        // Update count display
        if (selectedCount) {
            selectedCount.textContent = `${checkboxes.length} selected`;
        }
        
        // Force enable button
        if (bulkDeleteBtn) {
            bulkDeleteBtn.disabled = false;
            bulkDeleteBtn.classList.remove('bg-gray-400');
            bulkDeleteBtn.classList.add('bg-red-600');
            bulkDeleteBtn.title = `Delete Selected (${checkboxes.length})`;
            
            // Add click handler
            bulkDeleteBtn.onclick = function() {
                bulkDeleteJobs();
            };
            
            return `Bulk delete button enabled for ${checkboxes.length} selected items`;
        } else {
            return 'Bulk delete button not found';
        }
    } else {
        return 'No items selected, cannot enable bulk delete';
    }
}

// Make it available globally for console access
window.forceEnableBulkDelete = forceEnableBulkDelete;

// ==================== WHATSAPP FUNCTIONS ====================

/**
 * Send single job via WhatsApp
 */
function sendWhatsApp(jobId) {
    // Fetch job details from the API
    fetch(getLanguagePrefix() + `/jobs/api/job-details/${jobId}/`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const job = data.job;
                
                // Format the date
                const jobDate = new Date(job.date);
                const formattedDate = jobDate.toLocaleDateString('en-US', { 
                    year: 'numeric', 
                    month: 'short', 
                    day: '2-digit' 
                }).replace(/ /g, ' ');
                
                // Create WhatsApp message in the new format
                const message = `*Job Details Summary*\n\n` +
                    `${formattedDate} | ${job.job_size} | ${job.paper} | Qty: ${job.quantity} | Total: ₹${parseFloat(job.total).toFixed(0)} | Balance: ₹${parseFloat(job.bal_amt).toFixed(0)}\n` +
                    `${job.job_details}`;
                
                // Open WhatsApp with the message
                const whatsappUrl = `https://wa.me/?text=${encodeURIComponent(message)}`;
                window.open(whatsappUrl, '_blank');
            } else {
                alert('Error fetching job details');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Error sending WhatsApp message');
        });
}

/**
 * Send multiple jobs via WhatsApp
 */
function sendBulkWhatsApp() {
    const selectedCheckboxes = document.querySelectorAll('.job-checkbox:checked');
    
    if (selectedCheckboxes.length === 0) {
        alert('Please select at least one job to send via WhatsApp');
        return;
    }
    
    // Collect job IDs
    const jobIds = Array.from(selectedCheckboxes).map(checkbox => checkbox.value);
    
    // Fetch details for all selected jobs
    Promise.all(jobIds.map(jobId => 
        fetch(getLanguagePrefix() + `/jobs/api/job-details/${jobId}/`)
            .then(response => response.json())
    ))
    .then(jobDataArray => {
        // Filter successful responses
        const successfulJobs = jobDataArray.filter(data => data.success);
        
        if (successfulJobs.length === 0) {
            alert('Error fetching job details');
            return;
        }
        
        let message = `*Job Details Summary*\n\n`;
        let totalAmount = 0;
        let totalBalance = 0;
        
        successfulJobs.forEach(data => {
            const job = data.job;
            
            // Format the date
            const jobDate = new Date(job.date);
            const formattedDate = jobDate.toLocaleDateString('en-US', { 
                year: 'numeric', 
                month: 'short', 
                day: '2-digit' 
            }).replace(/ /g, ' ');
            
            message += `${formattedDate} | ${job.job_size} | ${job.paper} | Qty: ${job.quantity} | Total: ₹${parseFloat(job.total).toFixed(0)} | Balance: ₹${parseFloat(job.bal_amt).toFixed(0)}\n` +
                       `${job.job_details}\n\n`;
            
            totalAmount += parseFloat(job.total) || 0;
            totalBalance += parseFloat(job.bal_amt) || 0;
        });
        
        message += `*Summary*\n` +
                   `Total Jobs: ${successfulJobs.length}\n` +
                   `Total Amount: ₹${totalAmount.toFixed(0)}\n` +
                   `Total Balance: ₹${totalBalance.toFixed(0)}`;
        
        // Open WhatsApp with the message
        const whatsappUrl = `https://wa.me/?text=${encodeURIComponent(message)}`;
        window.open(whatsappUrl, '_blank');
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Error sending WhatsApp message');
    });
}