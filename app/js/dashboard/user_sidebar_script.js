// Sidebar Toggle Functionality
const sidebar = document.getElementById('sidebar');
const sidebarToggle = document.getElementById('sidebarToggle');
const mobileMenuToggle = document.getElementById('mobileMenuToggle');
let sidebarOverlay = null;

// Desktop sidebar expand/collapse
if (sidebarToggle) {
    sidebarToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        const isExpanding = !sidebar.classList.contains('expanded');
        sidebar.classList.toggle('expanded');
        localStorage.setItem('sidebarExpanded', sidebar.classList.contains('expanded'));

        // Close all submenus when collapsing
        if (!isExpanding) {
            document.querySelectorAll('.menu-item.has-submenu.open').forEach(item => {
                item.classList.remove('open');
            });
        }
    });
}

// Restore sidebar state from localStorage
if (localStorage.getItem('sidebarExpanded') === 'true') {
    sidebar.classList.add('expanded');
}

// Create sidebar overlay for mobile
function createSidebarOverlay() {
    if (!sidebarOverlay) {
        sidebarOverlay = document.createElement('div');
        sidebarOverlay.className = 'sidebar-overlay';
        document.body.appendChild(sidebarOverlay);

        sidebarOverlay.addEventListener('click', function() {
            closeSidebar();
        });
    }
    return sidebarOverlay;
}

// Open Sidebar
function openSidebar() {
    if (sidebar) {
        sidebar.classList.add('open');
        const overlay = createSidebarOverlay();
        overlay.classList.add('active');
    }
}

// Close Sidebar
function closeSidebar() {
    if (sidebar) {
        sidebar.classList.remove('open');
        if (sidebarOverlay) {
            sidebarOverlay.classList.remove('active');
        }
    }
}

// Toggle Sidebar
function toggleSidebar() {
    if (sidebar && sidebar.classList.contains('open')) {
        closeSidebar();
    } else {
        openSidebar();
    }
}

// Mobile Menu Toggle
if (mobileMenuToggle) {
    mobileMenuToggle.addEventListener('click', function(e) {
        e.stopPropagation();
        toggleSidebar();
    });
}

// Submenu Toggle
document.querySelectorAll('.menu-item.has-submenu > .menu-link').forEach(link => {
    link.addEventListener('click', function(e) {
        e.preventDefault();
        const menuItem = this.closest('.menu-item');
        const isOpen = menuItem.classList.contains('open');

        // Close all other submenus
        document.querySelectorAll('.menu-item.has-submenu').forEach(item => {
            if (item !== menuItem) {
                item.classList.remove('open');
            }
        });

        // Toggle current submenu
        menuItem.classList.toggle('open', !isOpen);
    });
});

// Handle menu link clicks (non-submenu items)
document.querySelectorAll('.menu-link:not(.has-submenu > .menu-link)').forEach(link => {
    link.addEventListener('click', function(e) {
        e.preventDefault();
        const route = this.dataset.route;

        // Remove active class from all menu links
        document.querySelectorAll('.menu-link').forEach(l => l.classList.remove('active'));
        document.querySelectorAll('.submenu-link').forEach(l => l.classList.remove('active'));

        // Add active class to clicked link
        this.classList.add('active');

        // Load view if function exists
        if (typeof loadView === 'function') {
            loadView(route);
        }

        // Close sidebar on mobile
        if (window.innerWidth <= 1024) {
            closeSidebar();
        }
    });
});

// Handle submenu link clicks
document.querySelectorAll('.submenu-link').forEach(link => {
    link.addEventListener('click', function(e) {
        e.preventDefault();
        const route = this.dataset.route;

        // Remove active class from all links
        document.querySelectorAll('.menu-link').forEach(l => l.classList.remove('active'));
        document.querySelectorAll('.submenu-link').forEach(l => l.classList.remove('active'));

        // Add active class to clicked link and parent menu link
        this.classList.add('active');
        const parentMenuItem = this.closest('.menu-item.has-submenu');
        if (parentMenuItem) {
            parentMenuItem.querySelector('.menu-link').classList.add('active');
        }

        // Load view if function exists
        if (typeof loadView === 'function') {
            loadView(route);
        }

        // Close sidebar on mobile
        if (window.innerWidth <= 1024) {
            closeSidebar();
        }
    });
});

// Handle profile button click
const profileBtn = document.querySelector('.profile-btn');
if (profileBtn) {
    profileBtn.addEventListener('click', function(e) {
        e.preventDefault();
        const route = this.dataset.route;

        // Remove active class from all menu links
        document.querySelectorAll('.menu-link').forEach(l => l.classList.remove('active'));
        document.querySelectorAll('.submenu-link').forEach(l => l.classList.remove('active'));

        // Load view if function exists
        if (typeof loadView === 'function') {
            loadView(route);
        }

        // Close sidebar on mobile
        if (window.innerWidth <= 1024) {
            closeSidebar();
        }
    });
}

// Close sidebar when clicking outside on mobile
document.addEventListener('click', function(event) {
    if (window.innerWidth <= 1024) {
        const isClickInsideSidebar = sidebar && sidebar.contains(event.target);
        const isClickOnToggle = mobileMenuToggle && mobileMenuToggle.contains(event.target);

        if (!isClickInsideSidebar && !isClickOnToggle && sidebar && sidebar.classList.contains('open')) {
            closeSidebar();
        }
    }
});

// Handle window resize
window.addEventListener('resize', function() {
    if (window.innerWidth > 1024) {
        closeSidebar();
    }
});

// Close sidebar when route changes on mobile (if loadView exists from app.js)
const originalLoadView = window.loadView;
if (originalLoadView) {
    window.loadView = function(viewName) {
        originalLoadView(viewName);
        if (window.innerWidth <= 1024) {
            closeSidebar();
        }
    };
}

// Profile Dropdown Toggle (for navbar profile if needed)
const profileToggle = document.getElementById('profileToggle');
const profileDropdown = document.getElementById('profileDropdown');
const profileDropdownContainer = profileToggle ? profileToggle.closest('.profile-dropdown') : null;

if (profileToggle && profileDropdown) {
    profileToggle.addEventListener('click', function(e) {
        e.stopPropagation();
        if (profileDropdownContainer) {
            profileDropdownContainer.classList.toggle('active');
        }
    });

    // Close dropdown when clicking outside
    document.addEventListener('click', function(event) {
        if (profileDropdownContainer && !profileDropdownContainer.contains(event.target)) {
            profileDropdownContainer.classList.remove('active');
        }
    });
}

// Set initial active state based on current route (if available)
function setActiveMenuItem(route) {
    // Remove all active classes
    document.querySelectorAll('.menu-link').forEach(l => l.classList.remove('active'));
    document.querySelectorAll('.submenu-link').forEach(l => l.classList.remove('active'));

    // Find and activate the matching link
    const menuLink = document.querySelector(`.menu-link[data-route="${route}"]`);
    const submenuLink = document.querySelector(`.submenu-link[data-route="${route}"]`);

    if (submenuLink) {
        submenuLink.classList.add('active');
        const parentMenuItem = submenuLink.closest('.menu-item.has-submenu');
        if (parentMenuItem) {
            parentMenuItem.classList.add('open');
            parentMenuItem.querySelector('.menu-link').classList.add('active');
        }
    } else if (menuLink) {
        menuLink.classList.add('active');
    }
}

// Export functions for external use
window.sidebarUtils = {
    open: openSidebar,
    close: closeSidebar,
    toggle: toggleSidebar,
    setActiveMenuItem: setActiveMenuItem
};
