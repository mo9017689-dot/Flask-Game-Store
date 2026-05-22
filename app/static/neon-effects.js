/* CYBERPUNK NEON GAMING EFFECTS - Interactive animations */

document.addEventListener('DOMContentLoaded', function() {
    initNavbarEffects();
    initScrollEffects();
    initButtonEffects();
    initCardAnimations();
    initParticleBackground();
});

function initNavbarEffects() {
    const navbar = document.querySelector('.site-header');
    let lastScrollY = 0;

    window.addEventListener('scroll', function() {
        lastScrollY = window.scrollY;
        if (lastScrollY > 50) {
            navbar.style.background = 'color-mix(in srgb, #59B292 96%, #FA6781 4%)';
            navbar.style.boxShadow = '0 6px 24px color-mix(in srgb, #59B292 35%, transparent 65%)';
        } else {
            navbar.style.background = '';
            navbar.style.boxShadow = '';
        }
    });
}

function initScrollEffects() {
    const elements = document.querySelectorAll('.card, .game-card, .panel');
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.animation = 'slideInUp 0.6s cubic-bezier(0.4, 0, 0.2, 1) forwards';
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1 });

    elements.forEach(el => observer.observe(el));
}

function initButtonEffects() {
    const buttons = document.querySelectorAll('.btn');

    buttons.forEach(btn => {
        btn.addEventListener('mouseenter', function() {
            this.style.transform = 'scale(1.05)';
        });

        btn.addEventListener('mouseleave', function() {
            this.style.transform = 'scale(1)';
        });
    });
}

function initCardAnimations() {
    const cards = document.querySelectorAll('.game-card');

    cards.forEach((card, index) => {
        card.style.animationDelay = `${index * 0.1}s`;
        card.addEventListener('mouseenter', function() {
            this.style.boxShadow = '0 14px 36px color-mix(in srgb, #59B292 28%, transparent 72%), 0 0 20px color-mix(in srgb, #FFC94D 35%, transparent 65%)';
        });
        card.addEventListener('mouseleave', function() {
            this.style.boxShadow = '';
        });
    });
}

function initParticleBackground() {
    const container = document.body;
    for (let i = 0; i < 3; i++) {
        const particle = document.createElement('div');
        const size = Math.random() * 300 + 100;
        const x = Math.random() * 100;
        const y = Math.random() * 100;
        const duration = Math.random() * 10 + 20;

        particle.style.cssText = `
            position: fixed;
            width: ${size}px;
            height: ${size}px;
            left: ${x}%;
            top: ${y}%;
            border-radius: 50%;
            background: radial-gradient(circle, color-mix(in srgb, #59B292 18%, transparent 82%) 0%, transparent 70%);
            pointer-events: none;
            z-index: -1;
            filter: blur(40px);
            animation: float ${duration}s ease-in-out infinite;
        `;

        container.appendChild(particle);
    }
}

const style = document.createElement('style');
style.textContent = `
    @keyframes float {
        0%, 100% { transform: translate(0, 0) scale(1); opacity: 0.5; }
        25% { transform: translate(30px, -30px) scale(1.1); opacity: 0.3; }
        50% { transform: translate(-20px, 20px) scale(1.2); opacity: 0.5; }
        75% { transform: translate(40px, 40px) scale(0.9); opacity: 0.3; }
    }
`;
document.head.appendChild(style);
