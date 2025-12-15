// Sidebar Toggle Functionality
const sidebar = document.getElementById('sidebar');
const mobileMenuToggle = document.getElementById('mobileMenuToggle');
let sidebarOverlay = null;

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

// Close sidebar when route changes on mobile
const originalLoadView = window.loadView;
if (originalLoadView) {
    window.loadView = function(viewName) {
        originalLoadView(viewName);
        if (window.innerWidth <= 1024) {
            closeSidebar();
        }
    };
}

// Profile Dropdown Toggle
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

