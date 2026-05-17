document.addEventListener('DOMContentLoaded', () => {
    const cartItems = document.getElementById('cartItems');
    const addItemBtn = document.getElementById('addItemBtn');
    const orderForm = document.getElementById('orderForm');
    const submitBtn = document.getElementById('submitBtn');
    const successMsg = document.getElementById('successMsg');

    const API_URL = 'http://food-delivery-alb-1920183676.us-east-1.elb.amazonaws.com/api/orders';
    let itemIdCounter = 0;

    function createCartItem() {
        itemIdCounter++;
        const id = itemIdCounter;

        const itemDiv = document.createElement('div');
        itemDiv.className = 'cart-item';
        itemDiv.id = `cart-item-${id}`;

        itemDiv.innerHTML = `
            <div class="input-group">
                <label>Item Name</label>
                <input type="text" class="item-name" placeholder="e.g. Burger" required>
            </div>
            <div class="input-group">
                <label>Quantity</label>
                <input type="number" class="item-qty" min="1" max="100" value="1" required>
            </div>
            <button type="button" class="remove-btn" onclick="document.getElementById('cart-item-${id}').remove()">
                <i class="ph-bold ph-trash"></i>
            </button>
        `;
        cartItems.appendChild(itemDiv);
    }

    // Initialize with one item
    createCartItem();

    addItemBtn.addEventListener('click', createCartItem);

    orderForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const itemElements = cartItems.querySelectorAll('.cart-item');
        if (itemElements.length === 0) {
            alert('Please add at least one item to your cart.');
            return;
        }

        const originalText = submitBtn.innerHTML;
        submitBtn.disabled = true;
        submitBtn.innerHTML = `<span>Placing...</span><i class="ph-bold ph-spinner ph-spin"></i>`;
        successMsg.style.display = 'none';

        const customerName = document.getElementById('customerName').value;
        const customerPhone = document.getElementById('customerPhone').value;
        const batchId = `BATCH-${Date.now()}`;

        const payloads = Array.from(itemElements).map(el => {
            return {
                item: el.querySelector('.item-name').value,
                quantity: parseInt(el.querySelector('.item-qty').value, 10),
                customer_name: customerName,
                customer_phone: customerPhone,
                batch_id: batchId
            };
        });

        try {
            // Execute parallel requests for all items
            const requests = payloads.map(payload =>
                fetch(API_URL, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                })
            );

            const responses = await Promise.all(requests);

            // Check for failures
            const failed = responses.some(res => !res.ok);
            if (failed) throw new Error('One or more items failed to submit.');

            // Success
            cartItems.innerHTML = '';
            createCartItem(); // Reset to 1 empty row
            successMsg.style.display = 'block';
            setTimeout(() => successMsg.style.display = 'none', 4000);

        } catch (error) {
            console.error('Error placing order:', error);
            alert(error.message);
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalText;
        }
    });
});
