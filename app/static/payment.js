async function revealCard(cardEl, cardUuid) {
    const pan = cardEl.querySelector('.vcard-pan');
    const details = cardEl.querySelector('.vcard-details');

    if (pan.classList.contains('revealed')) {
        pan.classList.remove('revealed');
        details.style.display = 'none';
        return;
    }

    try {
        const res = await fetch(`/payment/card/${cardUuid}/reveal`);
        const data = await res.json();
        if (data.success) {
            const card = data;
            pan.textContent = card.card_number || '****';
            details.querySelector('.vcard-number').textContent = `Number: ${card.card_number}`;
            details.querySelector('.vcard-cvv').textContent = `CVV: ${card.cvv}`;
            details.querySelector('.vcard-expiry').textContent = `Exp: ${card.exp_month}/${card.exp_year} · Last 4: ${card.last_four}`;
            pan.classList.add('revealed');
            details.style.display = 'block';
        } else {
            alert('Error: ' + (data.error || 'Could not retrieve card details'));
        }
    } catch (e) {
        alert('Error: Could not reach server');
    }
}
