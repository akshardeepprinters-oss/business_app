// Function to fetch and set job number
function fetchJobNumber() {
    fetch('/api/generate-job-card-number/')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                document.getElementById('jobCardInput').value = data.job_number;
            } else {
                console.error('Error fetching job number:', data.message);
                showErrorNotification('Failed to generate job number');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showErrorNotification('Failed to generate job number');
        });
}

// Function to show error notifications
function showErrorNotification(message) {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = 'fixed bottom-4 right-4 bg-red-500 text-white px-4 py-2 rounded-lg shadow-lg z-50';
    notification.textContent = message;
    
    // Add to DOM
    document.body.appendChild(notification);
    
    // Remove after 3 seconds
    setTimeout(() => {
        notification.remove();
    }, 3000);
}