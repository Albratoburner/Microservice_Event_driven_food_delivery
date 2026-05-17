document.addEventListener('DOMContentLoaded', () => {
    const orderForm = document.getElementById('orderForm');
    const orderLogs = document.getElementById('orderLogs');

    orderForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const itemName = document.getElementById('itemName').value;
        const quantity = parseInt(document.getElementById('quantity').value, 10);
        
        const payload = {
            item: itemName,
            quantity: quantity
        };

        try {
            // POST request to the API
            const response = await fetch('http://localhost:5001/api/orders', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                const errData = await response.json().catch(() => ({}));
                throw new Error(errData.detail || `Server error: ${response.status}`);
            }

            const data = await response.json();
            const orderId = data.order.id;
            
            // Append log item to the empty <ul>
            const li = document.createElement('li');
            li.innerHTML = `
                <div class="log-header">
                    <span class="log-id">Order #${orderId}</span>
                    <span class="log-status">Pending</span>
                </div>
                <div>Order #${orderId} Placed successfully! Status: Pending</div>
                <div style="font-size: 0.875rem; color: #94a3b8; margin-top: 4px;">Item: ${itemName} (Qty: ${quantity})</div>
            `;
            
            // Add to the top of the list
            if (orderLogs.firstChild) {
                orderLogs.insertBefore(li, orderLogs.firstChild);
            } else {
                orderLogs.appendChild(li);
            }
            
            // Reset form for next order
            orderForm.reset();
            
        } catch (error) {
            console.error('Error placing order:', error);
            alert(`Failed to place order: ${error.message}`);
        }
    });
});
