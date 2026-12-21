/*
 * Student Name: Ivan Tamrakar
 * Module: UFCFES-30-1 Web Development and Databases
 * File: nav.js - Handles active state for single-page scroll links
 */

document.addEventListener('DOMContentLoaded', function () {

    // Only the two in-page sections that have a matching nav link
    const sections = [
        document.getElementById('home'),
        document.getElementById('destinations')
    ].filter(Boolean); // remove nulls (e.g. when on the About/Login pages)

    // If we're not on the home page, there is nothing to spy on
    if (sections.length === 0) return;

    const spyLinks = document.querySelectorAll('.nav-links a[data-target]');

    // Toggle the .active class ONLY on the in-page links,
    // leaving About/Login/Register untouched
    function setActive(id) {
        spyLinks.forEach(link => {
            const li = link.parentElement;
            if (link.getAttribute('data-target') === id) {
                li.classList.add('active');
            } else {
                li.classList.remove('active');
            }
        });
    }

    // Decide which section the user is currently viewing
    function onScroll() {
        const offset = 120; // header height + a little breathing room
        const scrollPos = window.scrollY + offset;

        let currentId = sections[0].id; // default to the first section (home)

        for (const section of sections) {
            if (section.offsetTop <= scrollPos) {
                currentId = section.id; // last section we have scrolled past
            }
        }

        // If the user is at the very bottom, force the last section active
        if (window.innerHeight + window.scrollY >= document.body.offsetHeight - 5) {
            currentId = sections[sections.length - 1].id;
        }

        setActive(currentId);
    }

    // Throttle the scroll handler with requestAnimationFrame so it stays smooth
    let ticking = false;
    window.addEventListener('scroll', function () {
        if (!ticking) {
            window.requestAnimationFrame(function () {
                onScroll();
                ticking = false;
            });
            ticking = true;
        }
    });

    // Also update instantly when a link is clicked (before the smooth scroll finishes)
    spyLinks.forEach(link => {
        link.addEventListener('click', function () {
            setActive(this.getAttribute('data-target'));
        });
    });

    // Run once on load so the correct item is highlighted immediately
    onScroll();
});