// app.js

document.addEventListener("DOMContentLoaded", () => {
    
    // --- CONSTANTES Y ESTADO ---
    const API_URL = '/api'; 
    let activePage = "home";
    let cart = []; 

    // --- SELECTORES DEL DOM ---
    const pages = document.querySelectorAll('.page');
    const navButtons = document.querySelectorAll('.nav-btn');
    
    // Auth
    const openLoginBtn = document.getElementById('open-login');
    const logoutBtn = document.getElementById('logout-btn');
    const authModal = document.getElementById('auth-modal');
    const modalClose = document.getElementById('modal-close');
    const tabLogin = document.getElementById('tab-login');
    const tab = document.getElementById('tab-register');
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    
    // Notificaciones
    const notifBtn = document.getElementById('notif-btn');
    const notifCount = document.getElementById('notif-count');
    const notifModal = document.getElementById('notif-modal');
    const notifClose = document.getElementById('notif-close');
    const notifList = document.getElementById('notif-list');

    // Carrito
    const cartBtn = document.getElementById('cart-btn');
    const cartCount = document.getElementById('cart-count');
    const cartModal = document.getElementById('cart-modal');
    const cartClose = document.getElementById('cart-close');
    const cartCheckoutBtn = document.getElementById('cart-checkout-btn');

    // Historial
    const historialModal = document.getElementById('historial-modal');
    const historialClose = document.getElementById('historial-close');

    // Perfil
    const profileForm = document.getElementById('profile-form');

    // --- FUNCIONES DE AUTENTICACIÓN Y API ---

    const getToken = () => localStorage.getItem('access_token');
    const saveToken = (token) => localStorage.setItem('access_token', token);
    const clearToken = () => localStorage.removeItem('access_token');

    /** Fetch con manejo automático de tokens y errores 401 */
    const apiFetch = async (endpoint, options = {}) => {
        const token = getToken();
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const response = await fetch(`${API_URL}${endpoint}`, { ...options, headers });

        if (response.status === 401) { 
            logout();
            showMsg('login-msg', 'Tu sesión ha expirado. Por favor, inicia sesión de nuevo.');
            openAuth();
            throw new Error('Sesión expirada'); 
        }
        
        return response;
    };

    /** Muestra/oculta elementos según el estado de login y carga datos iniciales */
    const updateUI = () => {
        const token = getToken();
        if (token) {
            openLoginBtn.classList.add('hidden');
            logoutBtn.classList.remove('hidden');
            notifBtn.classList.remove('hidden');
            cartBtn.classList.remove('hidden'); 
            
            // Cargar datos (solo si está logueado)
            loadProfile();
            loadNotificaciones();
            if (activePage === 'mascotas') loadMascotas();
            if (activePage === 'citas') loadCitas();
        } else {
            openLoginBtn.classList.remove('hidden');
            logoutBtn.classList.add('hidden');
            notifBtn.classList.add('hidden');
            cartBtn.classList.add('hidden'); 

            // Limpiar datos
            clearProfileData();
            document.getElementById('mascotas-list').innerHTML = '<p>Inicia sesión para ver tus mascotas.</p>';
            document.getElementById('citas-list').innerHTML = '<p>Inicia sesión para ver tus citas.</p>';
            cart = [];
            updateCartBadge();
        }
    };

    /** Muestra un mensaje en los formularios */
    const showMsg = (elementId, message, isError = true) => {
        const msgEl = document.getElementById(elementId);
        if (msgEl) {
            msgEl.textContent = message;
            msgEl.style.color = isError ? '#b04b4b' : 'green';
        }
    };

    // --- LÓGICA DE NAVEGACIÓN ---
    const showPage = (pageId) => {
        if (!pageId) return;
        pages.forEach(page => page.classList.add('hidden'));
        const newPage = document.getElementById(pageId);
        if (newPage) newPage.classList.remove('hidden');
        
        navButtons.forEach(btn => {
            btn.classList.toggle('active', btn.dataset.route === pageId);
        });
        activePage = pageId;

        // Recargar datos dinámicos al visitar la página (si está logueado)
        if (pageId === 'catalog') loadProducts();
        if (getToken()) {
            if (pageId === 'profile') loadProfile();
            if (pageId === 'mascotas') loadMascotas();
            if (pageId === 'citas') {
                loadCitas();
                loadMascotas(); 
                loadVeterinarios();
            }
        }
    };

    // --- LÓGICA DE AUTENTICACIÓN (FORMULARIOS) ---
    const openAuth = () => authModal.classList.remove('hidden');
    const closeAuth = () => { 
        authModal.classList.add('hidden');
        showMsg('reg-msg', ''); // Limpiar mensajes
        showMsg('login-msg', '');
    }
    
    const setAuthTab = (tab) => {
        tabLogin.classList.toggle('active', tab === 'login');
        tabRegister.classList.toggle('active', tab === 'register');
        loginForm.classList.toggle('hidden', tab !== 'login');
        registerForm.classList.toggle('hidden', tab !== 'register');
        showMsg('reg-msg', ''); // Limpiar mensajes al cambiar de pestaña
        showMsg('login-msg', '');
    };

    // FORMULARIO DE REGISTRO
    registerForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        showMsg('reg-msg', 'Registrando...', false);
        const data = {
            name: document.getElementById('reg-name').value,
            lastname: document.getElementById('reg-lastname').value,
            email: document.getElementById('reg-email').value,
            phone: document.getElementById('reg-phone').value,
            password: document.getElementById('reg-password').value,
        };
        try {
            const response = await fetch(`/api/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data),
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.msg);
            showMsg('reg-msg', '¡Registro exitoso! Ahora puedes iniciar sesión.', false);
            e.target.reset();
            setTimeout(() => setAuthTab('login'), 1500);
        } catch (error) {
            showMsg('reg-msg', error.message || 'Error en el registro.');
        }
    });

    // FORMULARIO DE LOGIN
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        showMsg('login-msg', 'Iniciando sesión...', false);
        const data = {
            identifier: document.getElementById('login-identifier').value,
            password: document.getElementById('login-password').value,
        };
        try {
            // No usamos apiFetch aquí porque aún no tenemos token
            const response = await fetch(`/api/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data),
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.msg);
            
            // ¡Clave! Guardar el token y actualizar la UI
            saveToken(result.access_token);
            showMsg('login-msg', '¡Bienvenido!', false);
            
            setTimeout(() => {
                closeAuth();
                updateUI();
                showPage('profile');
            }, 1000);
        } catch (error) {
            showMsg('login-msg', error.message || 'Credenciales incorrectas.');
        }
    });

    const logout = () => {
        clearToken();
        updateUI();
        showPage('home');
    }
    logoutBtn.addEventListener('click', logout);

    // --- LÓGICA DE PERFIL EDITABLE ---
    const loadProfile = async () => {
        showMsg('profile-msg', 'Cargando perfil...', false);
        try {
            const response = await apiFetch('/profile');
            if (!response.ok) throw new Error('No se pudo cargar el perfil');
            const data = await response.json();
            
            // Rellenar el formulario
            document.getElementById('profile-name').value = data.nombre || '';
            document.getElementById('profile-email').value = data.correo || '';
            document.getElementById('profile-phone').value = data.telefono || '';
            
            // Rellenar los datos simulados
            document.getElementById('profile-wallet').textContent = data.wallet.toLocaleString() || '0';
            document.getElementById('profile-coins').textContent = data.coins.toLocaleString() || '0';
            showMsg('profile-msg', '', false); // Limpiar mensaje de carga
        } catch (error) {
            showMsg('profile-msg', 'Error al cargar el perfil.', true);
            console.error(error.message);
        }
    };
    
    const clearProfileData = () => {
        document.getElementById('profile-name').value = '';
        document.getElementById('profile-email').value = '';
        document.getElementById('profile-phone').value = '';
        document.getElementById('profile-wallet').textContent = '0';
        document.getElementById('profile-coins').textContent = '0';
    };

    profileForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        showMsg('profile-msg', 'Actualizando...', false);
        const data = {
            nombre: document.getElementById('profile-name').value,
            telefono: document.getElementById('profile-phone').value,
        };

        try {
            const response = await apiFetch('/profile', {
                method: 'PUT',
                body: JSON.stringify(data),
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.msg);

            showMsg('profile-msg', '¡Perfil actualizado con éxito!', false);
        } catch (error) {
            showMsg('profile-msg', error.message || 'Error al actualizar.');
        }
    });


    // --- LÓGICA DE PRODUCTOS Y CARRITO ---

    const loadProducts = async () => {
        const productList = document.getElementById('product-list');
        productList.innerHTML = '<p>Cargando productos...</p>';
        try {
            // Usamos fetch normal porque es una ruta pública
            const response = await fetch(`/api/products`);
            if (!response.ok) throw new Error('No se pudo cargar productos');
            const products = await response.json();
            
            productList.innerHTML = ''; 
            if (products.length === 0) {
                productList.innerHTML = '<p>No hay productos disponibles.</p>'; return;
            }
            
            products.forEach(p => {
                const card = document.createElement('div');
                card.className = 'product';
                card.innerHTML = `
                    <img src="${p.imagen_url}" alt="${p.title}" class="product-image">
                    <div class="product-info">
                        <div class="title">${p.title}</div>
                        <div class="desc">${p.desc}</div>
                        <div class="price">$${p.price.toLocaleString()}</div>
                        <button class="btn small btn-comprar" data-id="${p.id}" data-title="${p.title}" data-price="${p.price}">Comprar</button>
                    </div>
                `;
                productList.appendChild(card);
            });
        } catch (error) {
            productList.innerHTML = `<p>Error al cargar productos: ${error.message}</p>`;
        }
    };

    const addToCart = (product) => {
        if (!getToken()) {
            alert('Debes iniciar sesión para añadir productos al carrito.');
            openAuth();
            return;
        }

        const existingItem = cart.find(item => item.id === product.id);
        if (existingItem) {
            existingItem.cantidad++;
        } else {
            cart.push({
                id: product.id,
                title: product.title,
                price: product.price,
                cantidad: 1
            });
        }
        updateCartBadge();
        renderCartModal();
        cartModal.classList.remove('hidden'); // Abrir modal al añadir
    };

    const updateCartBadge = () => {
        const totalItems = cart.reduce((sum, item) => sum + item.cantidad, 0);
        cartCount.textContent = `(${totalItems})`;
    };

    const renderCartModal = () => {
        const cartItemsList = document.getElementById('cart-items-list');
        const cartTotal = document.getElementById('cart-total');
        
        cartItemsList.innerHTML = '';
        if (cart.length === 0) {
            cartItemsList.innerHTML = '<p>Tu carrito está vacío.</p>';
            cartTotal.textContent = '0';
            cartCheckoutBtn.disabled = true;
            return;
        }
        cartCheckoutBtn.disabled = false;

        let total = 0;
        cart.forEach(item => {
            const itemEl = document.createElement('div');
            itemEl.className = 'cart-item';
            itemEl.innerHTML = `
                <span>${item.title} (x${item.cantidad})</span>
                <span>$${(item.price * item.cantidad).toLocaleString()}</span>
            `;
            cartItemsList.appendChild(itemEl);
            total += item.price * item.cantidad;
        });

        cartTotal.textContent = total.toLocaleString();
    };

    const checkout = async () => {
        showMsg('cart-msg', 'Procesando...', false);
        try {
            const cartData = cart.map(item => ({ id: item.id, cantidad: item.cantidad }));
            const response = await apiFetch('/checkout', {
                method: 'POST',
                body: JSON.stringify({ cart: cartData }),
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.msg);

            showMsg('cart-msg', `¡Compra #${result.factura_id} finalizada!`, false);
            cart = []; // Limpiar carrito
            updateCartBadge();
            renderCartModal();
            loadProducts(); // Recargar productos para actualizar stock
        } catch (error) {
            showMsg('cart-msg', error.message || 'Error en la compra.');
        }
    };


    // --- LÓGICA DE MASCOTAS ---

    const loadMascotas = async () => {
        const mascotasList = document.getElementById('mascotas-list');
        const mascotaSelect = document.getElementById('cita-mascota');
        mascotasList.innerHTML = 'Cargando...';
        mascotaSelect.innerHTML = '<option value="">Selecciona una mascota...</option>';

        try {
            const response = await apiFetch('/mascotas');
            if (!response.ok) throw new Error('Error al cargar mascotas');
            const mascotas = await response.json();
            
            mascotasList.innerHTML = '';
            if (mascotas.length === 0) {
                mascotasList.innerHTML = '<p>Aún no tienes mascotas registradas.</p>';
            }

            mascotas.forEach(m => {
                const item = document.createElement('div');
                item.className = 'mascota-item';
                item.innerHTML = `
                    <div>
                        <strong>${m.nombre}</strong> (${m.especie} - ${m.raza || 'N/A'})
                        <br><small>Edad: ${m.edad || 'N/A'} años, Género: ${m.genero || 'N/A'}</small>
                    </div>
                    <div>
                        <button class="btn small ghost btn-historial" data-id="${m.id}">Ver Carnet</button>
                        <button class="btn small danger btn-delete-mascota" data-id="${m.id}">Eliminar</button>
                    </div>`;
                mascotasList.appendChild(item);
                
                const option = document.createElement('option');
                option.value = m.id;
                option.textContent = `${m.nombre} (${m.especie})`;
                mascotaSelect.appendChild(option);
            });
        } catch (error) {
            mascotasList.innerHTML = `<p>${error.message}</p>`;
        }
    };
    
    // FORMULARIO DE REGISTRO DE MASCOTA
    document.getElementById('mascota-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        showMsg('mascota-msg', 'Guardando...', false);
        const data = {
            nombre: document.getElementById('mascota-nombre').value,
            especie: document.getElementById('mascota-especie').value,
            raza: document.getElementById('mascota-raza').value,
            edad: document.getElementById('mascota-edad').value,
            genero: document.getElementById('mascota-genero').value,
        };
        try {
            const response = await apiFetch('/mascotas', { method: 'POST', body: JSON.stringify(data) });
            if (!response.ok) {
                const result = await response.json();
                throw new Error(result.msg || 'Error al guardar.');
            }
            showMsg('mascota-msg', '¡Mascota registrada!', false);
            e.target.reset(); 
            loadMascotas(); 
        } catch (error) {
            showMsg('mascota-msg', error.message);
        }
    });

    /** Elimina una mascota (Llamado por delegado) */
    const deleteMascota = async (mascotaId) => {
        if (!confirm('¿Estás seguro de que quieres eliminar esta mascota? Esta acción eliminará también sus citas e historial clínico.')) {
            return;
        }
        try {
            const response = await apiFetch(`/mascotas/${mascotaId}`, { method: 'DELETE' });
            if (!response.ok) {
                const result = await response.json();
                throw new Error(result.msg || 'Error al eliminar');
            }
            loadMascotas(); 
        } catch (error) {
            alert(error.message);
        }
    };


    // --- LÓGICA DE CITAS ---

    const loadCitas = async () => {
        const citasList = document.getElementById('citas-list');
        citasList.innerHTML = 'Cargando...';
        try {
            const response = await apiFetch('/citas');
            if (!response.ok) throw new Error('Error al cargar citas');
            const citas = await response.json();
            
            citasList.innerHTML = '';
            if (citas.length === 0) {
                citasList.innerHTML = '<p>No tienes citas programadas.</p>'; return;
            }

            citas.forEach(c => {
                const item = document.createElement('div');
                item.className = 'cita-item';
                item.innerHTML = `
                    <p><strong>Mascota:</strong> ${c.mascota_nombre || 'N/A'}</p>
                    <p><strong>Fecha:</strong> ${c.fecha} a las ${c.hora.substring(0, 5)}</p>
                    <p><strong>Motivo:</strong> ${c.motivo}</p>
                    <p><strong>Veterinario:</strong> ${c.veterinario_nombre || 'Por asignar'}</p>
                    <span class="status-badge">${c.estado}</span>`;
                citasList.appendChild(item);
            });
        } catch (error) {
            citasList.innerHTML = `<p>${error.message}</p>`;
        }
    };

    const loadVeterinarios = async () => {
        const vetSelect = document.getElementById('cita-veterinario');
        vetSelect.innerHTML = '<option value="">Selecciona un veterinario...</option>';
        try {
            const response = await apiFetch('/veterinarios');
            if (!response.ok) return;
            const vets = await response.json();
            vets.forEach(v => {
                const option = document.createElement('option');
                option.value = v.id;
                option.textContent = `${v.nombre} (${v.especialidad})`;
                vetSelect.appendChild(option);
            });
        } catch (error) { console.error('Error cargando veterinarios:', error); }
    };
    
    // FORMULARIO DE AGENDAR CITA
    document.getElementById('cita-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        showMsg('cita-msg', 'Agendando...', false);
        const data = {
            mascota_id: document.getElementById('cita-mascota').value,
            veterinario_id: document.getElementById('cita-veterinario').value,
            fecha: document.getElementById('cita-fecha').value,
            hora: document.getElementById('cita-hora').value,
            motivo: document.getElementById('cita-motivo').value,
        };
        try {
            const response = await apiFetch('/citas', { method: 'POST', body: JSON.stringify(data) });
            if (!response.ok) {
                const result = await response.json();
                throw new Error(result.msg || 'Error al agendar.');
            }
            showMsg('cita-msg', '¡Cita agendada exitosamente!', false);
            e.target.reset(); 
            loadCitas(); 
            loadNotificaciones(); 
        } catch (error) {
            showMsg('cita-msg', error.message);
        }
    });

    // --- LÓGICA DE NOTIFICACIONES ---
    const loadNotificaciones = async () => {
        notifList.innerHTML = 'Cargando...';
        try {
            const response = await apiFetch('/notificaciones');
            if (!response.ok) throw new Error('Error al cargar notificaciones');
            const notifs = await response.json();
            
            notifList.innerHTML = '';
            notifCount.textContent = `(${notifs.length})`;
            
            if (notifs.length === 0) {
                notifList.innerHTML = '<p>No tienes notificaciones nuevas.</p>'; return;
            }
            
            notifs.forEach(n => {
                const item = document.createElement('div');
                item.className = 'notif-item';
                item.innerHTML = `<p>${n.mensaje}</p><small>${new Date(n.fecha).toLocaleString()}</small>`;
                notifList.appendChild(item);
            });
        } catch (error) {
            notifList.innerHTML = `<p>${error.message}</p>`;
        }
    };
    
    // --- LÓGICA DE HISTORIAL (VACUNAS) ---
    const loadHistorial = async (mascotaId) => {
        document.getElementById('historial-mascota-nombre').textContent = '...';
        document.getElementById('historial-diagnostico').textContent = 'Cargando...';
        document.getElementById('historial-tratamiento').textContent = 'Cargando...';
        document.getElementById('vacunas-list').innerHTML = '';
        historialModal.classList.remove('hidden');

        try {
            const response = await apiFetch(`/mascotas/${mascotaId}/historial`);
            if (!response.ok) throw new Error('Error al cargar historial');
            const data = await response.json();

            document.getElementById('historial-mascota-nombre').textContent = data.mascota_nombre;
            document.getElementById('historial-diagnostico').textContent = data.diagnostico;
            document.getElementById('historial-tratamiento').textContent = data.tratamiento;
            
            const vacunasList = document.getElementById('vacunas-list');
            if (data.vacunas.length === 0) {
                vacunasList.innerHTML = '<tr><td colspan="3">No hay vacunas registradas.</td></tr>';
                return;
            }

            data.vacunas.forEach(v => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td>${v.nombre}</td>
                    <td>${v.fecha_aplicacion || 'N/A'}</td>
                    <td>${v.fecha_proxima || 'N/A'}</td>`;
                vacunasList.appendChild(tr);
            });
        } catch (error) {
            document.getElementById('historial-diagnostico').textContent = error.message;
        }
    };
    
    // --- EVENT LISTENERS GLOBALES ---

    // Navegación
    navButtons.forEach(btn => btn.addEventListener('click', () => showPage(btn.dataset.route)));
    document.querySelectorAll('.hero-btns button[data-route]').forEach(btn => btn.addEventListener('click', () => showPage(btn.dataset.route)));

    // Modales Auth
    openLoginBtn.addEventListener('click', () => { 
        setAuthTab('login');
        openAuth();
    });
    modalClose.addEventListener('click', closeAuth);
    tabLogin.addEventListener('click', () => setAuthTab('login'));
    tabRegister.addEventListener('click', () => setAuthTab('register'));
    
    // Modales Notificaciones
    notifBtn.addEventListener('click', () => notifModal.classList.remove('hidden'));
    notifClose.addEventListener('click', () => notifModal.classList.add('hidden'));

    // Modales Carrito
    cartBtn.addEventListener('click', () => {
        renderCartModal();
        cartModal.classList.remove('hidden');
    });
    cartClose.addEventListener('click', () => cartModal.classList.add('hidden'));
    cartCheckoutBtn.addEventListener('click', checkout);

    // Modal Historial
    historialClose.addEventListener('click', () => historialModal.classList.add('hidden'));

    // Listeners delegados para botones dinámicos (Comprar, Ver Carnet, Eliminar Mascota)
    document.body.addEventListener('click', (e) => {
        // Botón "Comprar" en catálogo
        const comprarBtn = e.target.closest('.btn-comprar');
        if (comprarBtn) {
            addToCart({
                id: parseInt(comprarBtn.dataset.id),
                title: comprarBtn.dataset.title,
                price: parseFloat(comprarBtn.dataset.price)
            });
            return;
        }

        // Botón "Ver Carnet" en mascotas
        const historialBtn = e.target.closest('.btn-historial');
        if (historialBtn) {
            loadHistorial(historialBtn.dataset.id);
            return;
        }
        
        // Botón "Eliminar" en mascotas
        const deleteBtn = e.target.closest('.btn-delete-mascota');
        if (deleteBtn) {
            deleteMascota(deleteBtn.dataset.id);
            return;
        }
    });

    // --- INICIALIZACIÓN ---
    updateUI();
    showPage(activePage);
    if (activePage === 'home' || activePage === 'catalog') {
        loadProducts();
    }
});