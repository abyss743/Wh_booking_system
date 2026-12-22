/*
 * Student Name: Ivan Tamrakar
 * Module: UFCFES-30-1 Web Development and Databases
 * File: validation.js - Client-side password matching validation
 */

document.addEventListener('DOMContentLoaded', function() {
    // --- Registration Form Validation ---
    const password = document.getElementById('password');
    const confirmPassword = document.getElementById('confirm_password');
    const emailInput = document.getElementById('email');
    const errorMsg = document.getElementById('passwordError');
    const emailError = document.getElementById('emailError');
    const submitBtn = document.getElementById('submitBtn');

    if (password && confirmPassword && errorMsg && submitBtn) {
        function checkPasswords() {
            if (password.value !== confirmPassword.value) {
                errorMsg.style.display = 'block';
                submitBtn.disabled = true;
                submitBtn.style.opacity = '0.5';
            } else {
                errorMsg.style.display = 'none';
                submitBtn.disabled = false;
                submitBtn.style.opacity = '1';
            }
        }
        password.addEventListener('input', checkPasswords);
        confirmPassword.addEventListener('input', checkPasswords);
    }

    // --- Email Validation ---
    if (emailInput && emailError) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        
        emailInput.addEventListener('input', function() {
            if (!emailRegex.test(emailInput.value)) {
                emailError.style.display = 'block';
                if (submitBtn) { submitBtn.disabled = true; submitBtn.style.opacity = '0.5'; }
            } else {
                emailError.style.display = 'none';
                if (submitBtn && password.value === confirmPassword.value) { 
                    submitBtn.disabled = false; 
                    submitBtn.style.opacity = '1'; 
                }
            }
        });
    }
});