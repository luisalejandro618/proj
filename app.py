import os
from flask import Flask, jsonify, request, render_template, g
from flask_cors import CORS
from flask_migrate import Migrate
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required, JWTManager
from datetime import datetime, time
from sqlalchemy.exc import SQLAlchemyError
from functools import wraps # Importar wraps

# Importa tu config
from config import Config

# Importa tus modelos
# CAMBIO: Importar Empleado, quitar Veterinario
from models import db, Cliente, Mascota, Producto, Cita, Empleado, Notificacion, HistorialClinico, Vacuna, Factura, FacturaProducto

# --- Configuración de la App ---
app = Flask(__name__) 
app.config.from_object(Config) 
CORS(app) 

# --- Inicialización ---
db.init_app(app)
migrate = Migrate(app, db)
jwt = JWTManager(app)

# --- Métodos de Diccionario (Asegura que estén disponibles) ---
# CAMBIO: Se quita el to_dict de Veterinario (ahora está en el modelo Empleado)

def vacuna_to_dict(self):
    return {
        "id": self.id, "nombre": self.nombre,
        "fecha_aplicacion": self.fecha_aplicacion.isoformat() if self.fecha_aplicacion else None,
        "fecha_proxima": self.fecha_proxima.isoformat() if self.fecha_proxima else None
    }
Vacuna.to_dict = vacuna_to_dict

def historial_to_dict_completo(self):
    mascota_nombre = self.mascota.nombre if self.mascota else "Mascota Eliminada"
    return {
        "id": self.id,
        "fecha_registro": self.fecha_registro.isoformat() if self.fecha_registro else None,
        "diagnostico": self.diagnostico, "tratamiento": self.tratamiento,
        "mascota_nombre": mascota_nombre,
        "vacunas": [v.to_dict() for v in self.vacunas]
    }
HistorialClinico.to_dict_completo = historial_to_dict_completo


# --- Ruta para servir el Frontend ---
@app.route('/')
def serve_index():
    return render_template('index.html')


# --- NUEVO: Helpers de Autenticación y Roles ---

def get_current_user_id_and_role():
    """Obtiene el rol y el ID del token JWT."""
    identity = get_jwt_identity() # Ej: "cliente_1" o "empleado_5"
    try:
        role, user_id_str = identity.split('_')
        return role, int(user_id_str)
    except (ValueError, TypeError, AttributeError):
        return None, None

def cliente_required(fn):
    """Decorador para rutas que solo Clientes pueden acceder."""
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        role, user_id = get_current_user_id_and_role()
        if role != 'cliente':
            return jsonify({"msg": "Acceso no autorizado: Se requiere rol de cliente"}), 403
        g.cliente_id = user_id # Guardamos el ID en el contexto de Flask
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    """Decorador para rutas de Empleados (admin, veterinario, peluquero)."""
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        role, user_id = get_current_user_id_and_role()
        if role not in ['admin', 'veterinario', 'peluquero']:
            return jsonify({"msg": "Acceso no autorizado: Se requiere rol de empleado"}), 403
        g.empleado_id = user_id
        g.empleado_role = role
        return fn(*args, **kwargs)
    return wrapper


# --- Rutas de API ---

# 1. AUTENTICACIÓN
@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    correo = data.get('email')
    password = data.get('password')
    nombre = data.get('name', 'Usuario') + ' ' + data.get('lastname', '')

    if not correo or not password:
        return jsonify({"msg": "Correo y contraseña son requeridos"}), 400
    
    if Cliente.query.filter_by(correo=correo).first() or Empleado.query.filter_by(correo=correo).first():
        return jsonify({"msg": "El correo ya está registrado"}), 400

    nuevo_cliente = Cliente(
        correo=correo,
        nombre=nombre.strip(),
        telefono=data.get('phone')
    )
    nuevo_cliente.set_password(password)
    
    try:
        db.session.add(nuevo_cliente)
        db.session.commit()
        return jsonify({"msg": "Usuario registrado exitosamente"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg": f"Error al registrar: {str(e)}"}), 500


@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    identifier = data.get('identifier')
    password = data.get('password')

    # CAMBIO: Sistema de login unificado
    cliente = Cliente.query.filter_by(correo=identifier).first()
    if cliente and cliente.check_password(password):
        # Creamos identidad "cliente_ID"
        identity = f"cliente_{cliente.id}"
        access_token = create_access_token(identity=identity)
        return jsonify(access_token=access_token, role="cliente"), 200

    empleado = Empleado.query.filter_by(correo=identifier).first()
    if empleado and empleado.check_password(password):
        # Creamos identidad "empleado_ID"
        identity = f"empleado_{empleado.id}"
        access_token = create_access_token(identity=identity)
        return jsonify(access_token=access_token, role=empleado.role), 200
    
    # Si ninguno coincide
    return jsonify({"msg": "Credenciales incorrectas"}), 401

# 2. PERFIL (Solo Clientes)
@app.route('/api/profile', methods=['GET', 'PUT'])
@cliente_required # CAMBIO: Usar decorador de cliente
def profile():
    # CAMBIO: Obtener ID del contexto 'g'
    cliente_id = g.cliente_id 
        
    cliente = Cliente.query.get(cliente_id)
    
    if not cliente:
        # Esto no debería pasar si el token es válido, pero es una buena práctica
        return jsonify({"msg": "Usuario no encontrado"}), 404
        
    if request.method == 'PUT':
        data = request.json
        cliente.nombre = data.get('nombre', cliente.nombre)
        cliente.telefono = data.get('telefono', cliente.telefono)
        try:
            db.session.commit()
            return jsonify({"msg": "Perfil actualizado", "cliente": cliente.to_dict()}), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({"msg": f"Error al actualizar: {str(e)}"}), 500

    # GET
    profile_data = cliente.to_dict()
    profile_data['wallet'] = 500000 
    profile_data['coins'] = 1100
    
    return jsonify(profile_data), 200

# 3. PRODUCTOS (Público/Cualquier rol)
@app.route('/api/products', methods=['GET'])
def get_products():
    productos = Producto.query.all()
    return jsonify([p.to_dict() for p in productos]), 200

# 4. MASCOTAS (Solo Clientes)
@app.route('/api/mascotas', methods=['GET', 'POST'])
@cliente_required # CAMBIO
def handle_mascotas():
    cliente_id = g.cliente_id # CAMBIO
    
    if request.method == 'POST':
        data = request.json
        nueva_mascota = Mascota(
            nombre=data.get('nombre'),
            especie=data.get('especie'),
            raza=data.get('raza'),
            edad=data.get('edad'),
            genero=data.get('genero'),
            cliente_id=cliente_id
        )
        try:
            db.session.add(nueva_mascota)
            db.session.flush() 
            historial = HistorialClinico(mascota_id=nueva_mascota.id)
            db.session.add(historial)
            db.session.commit()
            return jsonify(nueva_mascota.to_dict()), 201
        except Exception as e:
            db.session.rollback()
            return jsonify({"msg": f"Error al registrar mascota: {str(e)}"}), 500

    # GET
    mascotas = Mascota.query.filter_by(cliente_id=cliente_id).all()
    return jsonify([m.to_dict() for m in mascotas]), 200

@app.route('/api/mascotas/<int:mascota_id>', methods=['DELETE'])
@cliente_required # CAMBIO
def delete_mascota_detail(mascota_id):
    cliente_id = g.cliente_id # CAMBIO
    mascota = Mascota.query.get_or_404(mascota_id)
    
    if mascota.cliente_id != cliente_id:
        return jsonify({"msg": "Acceso no autorizado a esta mascota"}), 403
        
    try:
        db.session.delete(mascota)
        db.session.commit()
        return jsonify({"msg": "Mascota eliminada"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg": f"Error al eliminar: {str(e)}"}), 500

# 5. CITAS (Solo Clientes)
@app.route('/api/citas', methods=['GET', 'POST'])
@cliente_required # CAMBIO
def handle_citas():
    cliente_id = g.cliente_id # CAMBIO
    
    if request.method == 'POST':
        # Esta ruta es para que el CLIENTE SOLICITE una cita
        data = request.json
        try:
            fecha = datetime.fromisoformat(data.get('fecha')).date()
            hora = time.fromisoformat(data.get('hora'))
        except (ValueError, TypeError):
            return jsonify({"msg": "Formato de fecha u hora inválido"}), 400

        mascota = Mascota.query.filter_by(id=data.get('mascota_id'), cliente_id=cliente_id).first()
        if not mascota:
            return jsonify({"msg": "Mascota no encontrada o no te pertenece"}), 404
        
        tipo_servicio = data.get('tipo_servicio') # 'vacunacion', 'baño', etc.
        if not tipo_servicio:
            return jsonify({"msg": "El tipo de servicio es requerido"}), 400
            
        nueva_cita = Cita(
            fecha=fecha, hora=hora,
            motivo=data.get('motivo'),
            tipo_servicio=tipo_servicio,
            cliente_id=cliente_id,
            mascota_id=data.get('mascota_id'),
            empleado_id=None, # Un admin debe asignarlo
            estado='Solicitada' # CAMBIO: Estado inicial
        )
        try:
            db.session.add(nueva_cita)
            
            # Notificación para el cliente de que su solicitud fue recibida
            notif = Notificacion(
                mensaje=f"Solicitud de cita para {mascota.nombre} recibida. Espera confirmación.",
                tipo="Cita", cliente_id=cliente_id
            )
            db.session.add(notif)
            
            db.session.commit()
            return jsonify(nueva_cita.to_dict()), 201
        except Exception as e:
            db.session.rollback()
            return jsonify({"msg": f"Error al solicitar cita: {str(e)}"}), 500

    # GET (Cliente ve sus propias citas)
    citas = Cita.query.filter_by(cliente_id=cliente_id).order_by(Cita.fecha.desc()).all()
    return jsonify([c.to_dict() for c in citas]), 200

# 6. NOTIFICACIONES (Solo Clientes)
@app.route('/api/notificaciones', methods=['GET'])
@cliente_required # CAMBIO
def get_notificaciones():
    cliente_id = g.cliente_id # CAMBIO
    notificaciones = Notificacion.query.filter_by(cliente_id=cliente_id, leida=False).order_by(Notificacion.fecha_envio.desc()).all()
    
    return jsonify([{
        "id": n.id, "mensaje": n.mensaje,
        "fecha": n.fecha_envio.isoformat(), "tipo": n.tipo
    } for n in notificaciones]), 200

# 7. VETERINARIOS (CAMBIO A EMPLEADOS)
@app.route('/api/empleados', methods=['GET'])
@jwt_required() # Cualquier usuario logueado (cliente o admin) puede verlos
def get_empleados():
    # Devolvemos solo personal que atiende, no admins
    roles_visibles = ['veterinario', 'peluquero']
    empleados = Empleado.query.filter(Empleado.role.in_(roles_visibles)).all()
    return jsonify([v.to_dict() for v in empleados]), 200

# 8. HISTORIAL (Solo Clientes)
@app.route('/api/mascotas/<int:mascota_id>/historial', methods=['GET'])
@cliente_required # CAMBIO
def get_historial_mascota(mascota_id):
    cliente_id = g.cliente_id # CAMBIO
    mascota = Mascota.query.get_or_404(mascota_id)
    
    if mascota.cliente_id != cliente_id:
        return jsonify({"msg": "Acceso no autorizado"}), 403
        
    historial = mascota.historial_clinico
    
    if not historial:
        try:
            historial = HistorialClinico(
                mascota_id=mascota.id, 
                diagnostico="Sin historial registrado.", 
                tratamiento="Sin historial registrado."
            )
            db.session.add(historial)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return jsonify({"msg": f"Error al crear historial: {str(e)}"}), 500
            
    return jsonify(historial.to_dict_completo()), 200

# 9. CHECKOUT (COMPRA) (Solo Clientes)
@app.route('/api/checkout', methods=['POST'])
@cliente_required # CAMBIO
def checkout():
    cliente_id = g.cliente_id # CAMBIO
    cart_items = request.json.get('cart')

    if not cart_items:
        return jsonify({"msg": "Carrito vacío"}), 400

    try:
        monto_total = 0
        productos_para_facturar = []
        for item in cart_items:
            producto = Producto.query.get(item['id'])
            if not producto:
                return jsonify({"msg": f"Producto con ID {item['id']} no encontrado"}), 404
            if producto.cantidad_stock < item['cantidad']:
                return jsonify({"msg": f"Stock insuficiente para {producto.nombre}"}), 400
            monto_total += producto.precio * item['cantidad']
            productos_para_facturar.append({
                "producto_obj": producto, "cantidad": item['cantidad'], "precio_unitario": producto.precio
            })

        nueva_factura = Factura(
            monto_total=monto_total, cliente_id=cliente_id, metodo_pago="Simulado" 
        )
        db.session.add(nueva_factura)
        db.session.flush() 

        for item_data in productos_para_facturar:
            factura_item = FacturaProducto(
                factura_id=nueva_factura.id,
                producto_id=item_data['producto_obj'].id,
                cantidad=item_data['cantidad'],
                precio_unitario=item_data['precio_unitario']
            )
            db.session.add(factura_item)
            item_data['producto_obj'].cantidad_stock -= item_data['cantidad']

        db.session.commit()
        
        return jsonify({
            "msg": "Compra finalizada exitosamente",
            "factura_id": nueva_factura.id,
            "monto_total": monto_total
        }), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"msg": "Error en la base de datos", "error": str(e)}), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg": "Error inesperado", "error": str(e)}), 500


# --- NUEVO: Rutas de Administración ---

@app.route('/api/admin/citas', methods=['POST'])
@admin_required
def admin_crear_cita():
    """Admin agenda una cita directamente para un cliente (ya confirmada)."""
    data = request.json
    admin_id = g.empleado_id # Quién la está agendando
    
    try:
        fecha = datetime.fromisoformat(data.get('fecha')).date()
        hora = time.fromisoformat(data.get('hora'))
        cliente_id = int(data.get('cliente_id'))
        mascota_id = int(data.get('mascota_id'))
        empleado_id_asignado = int(data.get('empleado_id', admin_id)) # Asignarse a sí mismo o a otro
        
        # Verificar que la mascota pertenece al cliente
        mascota = Mascota.query.filter_by(id=mascota_id, cliente_id=cliente_id).first()
        if not mascota:
            return jsonify({"msg": "Mascota no encontrada o no pertenece al cliente"}), 404

        nueva_cita = Cita(
            fecha=fecha, hora=hora,
            motivo=data.get('motivo'),
            tipo_servicio=data.get('tipo_servicio'),
            cliente_id=cliente_id,
            mascota_id=mascota_id,
            empleado_id=empleado_id_asignado,
            estado='Programada' # El admin la programa directamente
        )
        db.session.add(nueva_cita)
        
        # Notificar al cliente
        notif = Notificacion(
            mensaje=f"Se agendó una nueva cita para {mascota.nombre} el {fecha} a las {hora}.",
            tipo="Cita", cliente_id=cliente_id
        )
        db.session.add(notif)
        
        db.session.commit()
        return jsonify(nueva_cita.to_dict()), 201

    except (ValueError, TypeError):
        return jsonify({"msg": "Formato de datos inválido"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg": f"Error al agendar cita: {str(e)}"}), 500

@app.route('/api/admin/citas/solicitadas', methods=['GET'])
@admin_required
def admin_get_citas_solicitadas():
    """Admin ve todas las citas que están pendientes de aprobación."""
    citas = Cita.query.filter_by(estado='Solicitada').order_by(Cita.fecha).all()
    return jsonify([c.to_dict() for c in citas]), 200

@app.route('/api/admin/citas/<int:cita_id>/confirmar', methods=['PUT'])
@admin_required
def admin_confirmar_cita(cita_id):
    """Admin confirma una cita solicitada y le asigna un empleado."""
    cita = Cita.query.get_or_404(cita_id)
    if cita.estado != 'Solicitada':
        return jsonify({"msg": "La cita no está en estado 'Solicitada'"}), 400
        
    data = request.json
    empleado_id_asignado = data.get('empleado_id')
    if not empleado_id_asignado:
        return jsonify({"msg": "Se requiere un 'empleado_id' para confirmar"}), 400
        
    empleado = Empleado.query.get(empleado_id_asignado)
    if not empleado:
        return jsonify({"msg": "Empleado no encontrado"}), 404

    try:
        cita.estado = 'Programada'
        cita.empleado_id = empleado_id_asignado
        
        # Notificar al cliente
        notif = Notificacion(
            mensaje=f"¡Cita confirmada! Tu cita para {cita.mascota.nombre} el {cita.fecha} a las {cita.hora} ha sido programada con {empleado.nombre}.",
            tipo="Cita", cliente_id=cita.cliente_id
        )
        db.session.add(notif)
        
        db.session.commit()
        return jsonify(cita.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg": f"Error al confirmar cita: {str(e)}"}), 500


@app.route('/api/admin/notificaciones', methods=['POST'])
@admin_required
def admin_enviar_notificacion():
    """Admin envía una notificación manual a un cliente."""
    data = request.json
    cliente_id = data.get('cliente_id')
    mensaje = data.get('mensaje')
    tipo = data.get('tipo', 'Aviso') # 'Aviso', 'Recordatorio', 'Promoción'
    
    if not cliente_id or not mensaje:
        return jsonify({"msg": "Se requiere 'cliente_id' y 'mensaje'"}), 400
        
    if not Cliente.query.get(cliente_id):
        return jsonify({"msg": "Cliente no encontrado"}), 404
        
    try:
        notif = Notificacion(
            mensaje=mensaje,
            tipo=tipo,
            cliente_id=cliente_id
        )
        db.session.add(notif)
        db.session.commit()
        return jsonify({"msg": "Notificación enviada"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg": f"Error al enviar notificación: {str(e)}"}), 500


# --- Funciones para poblar la base de datos (se mantienen) ---
def seed_database():
    print("Buscando productos...")
    if Producto.query.first():
        print("La base de datos de productos ya está poblada.")
    else:
        print("Poblando la base de datos con productos de ejemplo...")
        
        productos_ejemplo = [
            {"nombre": "Dog Chow 20kg", "descripcion": "Alimento completo para perro adulto.", "precio": 85000, "stock": 50, "img": "https://images.unsplash.com/photo-1587300003388-59208cc962cb?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
            {"nombre": "Cat Chow 8kg", "descripcion": "Alimento para gato adulto sabor salmón.", "precio": 62000, "stock": 40, "img": "https://images.unsplash.com/photo-1592194522823-0c4902d5e687?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
            {"nombre": "Pro Plan Perro 15kg", "descripcion": "Alimento premium con OptiLife.", "precio": 150000, "stock": 20, "img": "https://images.unsplash.com/photo-1529429617124-95b109e86bb8?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
            # ... (se acortó por brevedad, pero tu lógica de 100 productos está bien)
        ]
        
        for prod in productos_ejemplo:
            db.session.add(Producto(
                nombre=prod['nombre'],
                descripcion=prod['descripcion'],
                precio=prod['precio'],
                cantidad_stock=prod['stock'],
                imagen_url=prod.get('img', f"https://picsum.photos/400/400?random={prod['nombre']}")
            ))
        db.session.commit()
        print("¡Productos de ejemplo cargados!")


# --- Inicializador de la App ---
if __name__ == '__main__':
    basedir = os.path.abspath(os.path.dirname(__file__))
    instance_path = os.path.join(basedir, 'instance')
    if not os.path.exists(instance_path):
        os.makedirs(instance_path)

    with app.app_context():
        db.create_all()
        
        seed_database() 
        
        # CAMBIO: Poblar con Empleados en lugar de Veterinarios
        if not Empleado.query.first():
            print("Cargando empleados de ejemplo...")
            # Admin
            admin = Empleado(nombre="Admin General", correo="admin@vet.com", role="admin", especialidad="Administración")
            admin.set_password("admin123") # ¡Usa una contraseña segura!
            db.session.add(admin)
            
            # Veterinario
            vet1 = Empleado(nombre="Dr. Canino", correo="dr.canino@vet.com", role="veterinario", especialidad="Medicina General")
            vet1.set_password("vet123")
            db.session.add(vet1)

            # Peluquero
            peluquero1 = Empleado(nombre="Estilista Guau", correo="peluqueria@vet.com", role="peluquero", especialidad="Peluquería Canina")
            peluquero1.set_password("pelu123")
            db.session.add(peluquero1)
            
            db.session.commit()
            print("Empleados de ejemplo creados.")
            print("Usuario Admin: admin@vet.com, Pass: admin123")
            
    app.run(debug=True, port=5000)