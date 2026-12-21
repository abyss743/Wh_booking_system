/*
 * Student Name: Ivan Tamrakar
 * Module: UFCFES-30-1 Web Development and Databases
 * File: validation.js - Client-side password matching validation
 */

document.addEventListener('DOMContentLoaded', function() {
    const password = document.getElementById('password');
    const confirmPassword = document.getElementById('confirm_password');
    const errorMsg = document.getElementById('passwordError');
    const submitBtn = document.getElementById('submitBtn');

    // Only run if these elements exist on the current page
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
});