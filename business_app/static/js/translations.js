// Marathi translations dictionary
const translations = {
  // Common terms
  "Job List": "कामांची यादी",
  "Balance": "बाकी",
  "Total": "एकूण",
  "Amount": "रक्कम",
  "Date": "तारीख",
  "Payment": "देय",
  "History": "इतिहास",
  "Jobs": "कामे",
  "Dashboard": "डॅशबोर्ड",
  "Logout": "बाहेर पडा",
  "Welcome": "स्वागत आहे",
  "User": "वापरकर्ता",
  "Record Payment": "देयक नोंदवा",
  "Pending Payments": "प्रलंबित देयके",
  "Suppliers": "पुरवठादार",
  "Additions": "जोडा",
  "Reports": "अहवाल",
  "Add User": "वापरकर्ता जोडा",
  "All Users": "सर्व वापरकर्ते",
  "Log Out": "बाहेर पडा",
  "Payment History": "देयक इतिहास",
  "Job Entry": "काम नोंदणी",
  "Job Lists": "कामांची यादी",
  "My Jobs": "माझी कामे",
  "Recent Payment": "अलीकडील देयक",
  "Total Balance Amount": "एकूण बाकी रक्कम",
  "Most Recent Payment": "अलीकडील देयक",
  "No jobs found": "कामे सापडली नाहीत",
  "Your job history will appear here": "तुमचा कामांचा इतिहास येथे दिसेल",
  "Payment Mode": "देयक पद्धत",
  "Cash": "रोख",
  "UPI": "UPI",
  "Bank Transfer": "बँक हस्तांतरण",
  "Cheque": "चेक",
  "Status": "स्थिती",
  "Approved": "मंजूर",
  "Pending": "प्रलंबित",
  "Rejected": "नाकारले",
  "Recorded By": "नोंदवलेला",
  "No Payment History": "देयक इतिहास नाही",
  "No payments have been recorded for this customer yet": "या ग्राहकासाठी अद्याप कोणतेही देयक नोंदवलेले नाही",
  
  // Customer Payment History page
  "Customer": "ग्राहक",
  "Back to Job List": "कामांच्या यादीवर परत जा",
  "Back to Dashboard": "डॅशबोर्डवर परत जा",
  "Total Payments": "एकूण देयके",
  "Total Amount": "एकूण रक्कम",
  "Latest Payment": "अलीकडील देयक",
  "No payments yet": "अद्याप कोणतेही देयक नाही",
  "Customer Info": "ग्राहक माहिती",
  "No Payment History": "देयक इतिहास नाही",
  "No payments have been recorded for this customer yet": "या ग्राहकासाठी अद्याप कोणतेही देयक नोंदवलेले नाही",
  
  // Customer Job List page
  "Welcome User": "स्वागत आहे",
  "Total Jobs": "एकूण कामे",
  "Job Size": "कामाचा आकार",
  "Paper": "पेपर",
  "Quantity": "प्रमाण",
  "Received": "प्राप्त",
  "Description": "वर्णन",
  "Welcome,": "स्वागत आहे,",
  "jobs": "कामे",
  "₹": "₹"
};

// Function to translate text based on current language
function translateText(text, language) {
  // Trim whitespace for comparison
  const trimmedText = text.trim();
  
  if (language === 'mr' && translations[trimmedText]) {
    return translations[trimmedText];
  }
  
  // Handle special case for currency symbol
  if (language === 'mr' && trimmedText === '₹') {
    return '₹';
  }
  
  return text;
}

// Function to apply translations to the page
function applyTranslations() {
  const currentLanguage = localStorage.getItem('preferredLanguage') || 'en';
  
  if (currentLanguage === 'mr') {
    // Translate all text nodes
    const walker = document.createTreeWalker(
      document.body,
      NodeFilter.SHOW_TEXT,
      null,
      false
    );
    
    const textNodes = [];
    let node;
    
    while (node = walker.nextNode()) {
      if (node.nodeValue.trim()) {
        textNodes.push(node);
      }
    }
    
    textNodes.forEach(textNode => {
      const originalText = textNode.nodeValue;
      const translatedText = translateText(originalText, currentLanguage);
      if (originalText !== translatedText) {
        textNode.nodeValue = translatedText;
      }
    });
    
    // Translate attributes
    document.querySelectorAll('[data-translate]').forEach(element => {
      const key = element.getAttribute('data-translate');
      const translated = translateText(key, currentLanguage);
      if (translated !== key) {
        element.textContent = translated;
      }
    });
  }
}

// Apply translations when the page loads
document.addEventListener('DOMContentLoaded', function() {
  applyTranslations();
});