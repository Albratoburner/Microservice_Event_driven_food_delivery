document.addEventListener('DOMContentLoaded', () => {
    const dashboard = document.getElementById('dashboard');
    const API_URL = 'http://food-delivery-alb-1920183676.us-east-1.elb.amazonaws.com/api/orders';

    async function fetchOrders() {
        try {
            const response = await fetch(API_URL);
            if (!response.ok) throw new Error('Failed to fetch');
            const orders = await response.json();
            renderDashboard(orders);
        } catch (error) {
            console.error('Polling error:', error);
        }
    }

    function getStatusDetails(status) {
        if (status === 'Cooking') {
            return { class: 'status-cooking', icon: 'ph-fire', cardClass: 'is-cooking' };
        }
        if (status === 'Ready For Pickup') {
            return { class: 'status-ready', icon: 'ph-check-circle', cardClass: 'is-ready' };
        }
        return { class: 'status-pending', icon: 'ph-hourglass-medium', cardClass: '' };
    }

    function renderDashboard(orders) {
        if (!orders || orders.length === 0) {
            dashboard.innerHTML = `
                <div class="empty-state">
                    <i class="ph ph-tray"></i>
                    <span>No active orders. Kitchen is waiting!</span>
                </div>
            `;
            return;
        }

        // Sort orders by ID descending (newest first)
        orders.sort((a, b) => b.id - a.id);

        // Group by batch_id
        const grouped = {};
        const batchOrder = []; // To maintain sort order

        orders.forEach(order => {
            const batch = order.batch_id || 'Legacy';
            if (!grouped[batch]) {
                grouped[batch] = {
                    batch_id: batch,
                    customer_name: order.customer_name || 'Unknown',
                    customer_phone: order.customer_phone || 'Unknown',
                    items: []
                };
                batchOrder.push(batch);
            }
            grouped[batch].items.push(order);
        });

        let newHTML = '';

        batchOrder.forEach((batchId, bIndex) => {
            const group = grouped[batchId];
            const batchAnimDelay = Math.min(bIndex * 0.1, 0.5);

            let itemsHTML = '';
            group.items.forEach((order, iIndex) => {
                const details = getStatusDetails(order.status);
                const itemAnimDelay = batchAnimDelay + (iIndex * 0.05);

                itemsHTML += `
                    <div class="order-card ${details.cardClass}" style="animation-delay: ${itemAnimDelay}s">
                        <div class="order-info">
                            <span class="order-id">#ORD-${order.id.toString().padStart(4, '0')}</span>
                            <span class="order-item">${order.item}</span>
                            <span class="order-qty"><i class="ph-fill ph-stack"></i> Qty: ${order.quantity}</span>
                        </div>
                        <div class="status-badge ${details.class}">
                            <i class="ph-bold ${details.icon}"></i>
                            ${order.status}
                        </div>
                    </div>
                `;
            });

            newHTML += `
                <div class="batch-card" style="animation-delay: ${batchAnimDelay}s">
                    <div class="batch-header">
                        <div class="batch-customer">
                            <i class="ph-bold ph-user-circle"></i>
                            <div>
                                <h3>${group.customer_name}</h3>
                                <span class="batch-phone"><i class="ph-fill ph-phone"></i> ${group.customer_phone}</span>
                            </div>
                        </div>
                        <span class="batch-id-badge">${batchId}</span>
                    </div>
                    <div class="batch-items">
                        ${itemsHTML}
                    </div>
                </div>
            `;
        });

        dashboard.innerHTML = newHTML;
    }

    fetchOrders();
    setInterval(fetchOrders, 2000);
});
