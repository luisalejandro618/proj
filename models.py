from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

# --- Modelos Principales del Proyecto SENA ---

class Cliente(db.Model):
    __tablename__ = 'cliente'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    correo = db.Column(db.String(120), unique=True, nullable=False)
    telefono = db.Column(db.String(20))
    direccion = db.Column(db.String(200))
    password_hash = db.Column(db.String(256), nullable=False)

    # Relaciones
    mascotas = db.relationship('Mascota', back_populates='propietario', lazy=True, cascade="all, delete-orphan")
    citas = db.relationship('Cita', back_populates='cliente', lazy=True, cascade="all, delete-orphan")
    facturas = db.relationship('Factura', back_populates='cliente', lazy=True, cascade="all, delete-orphan")
    notificaciones = db.relationship('Notificacion', back_populates='cliente', lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id, "nombre": self.nombre, "correo": self.correo,
            "telefono": self.telefono, "direccion": self.direccion
        }

# NUEVO MODELO DE EMPLEADO (REEMPLAZA A VETERINARIO)
class Empleado(db.Model):
    __tablename__ = 'empleado'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    correo = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    # Roles: 'admin', 'veterinario', 'peluquero'
    role = db.Column(db.String(50), nullable=False, default='veterinario')
    especialidad = db.Column(db.String(100)) # 'Cirugía', 'Peluquería Canina', etc.

    # Relación a Citas que este empleado tiene asignadas
    citas_asignadas = db.relationship('Cita', back_populates='empleado', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "role": self.role,
            "especialidad": self.especialidad
        }


class Mascota(db.Model):
    __tablename__ = 'mascota'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    especie = db.Column(db.String(50))
    raza = db.Column(db.String(50))
    edad = db.Column(db.Integer)
    genero = db.Column(db.String(20))
    cliente_id = db.Column(db.Integer, db.ForeignKey('cliente.id'), nullable=False)

    # Relaciones
    propietario = db.relationship('Cliente', back_populates='mascotas')
    citas = db.relationship('Cita', back_populates='mascota', lazy=True, cascade="all, delete-orphan")
    historial_clinico = db.relationship('HistorialClinico', back_populates='mascota', uselist=False, lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id, "nombre": self.nombre, "especie": self.especie,
            "raza": self.raza, "edad": self.edad, "genero": self.genero,
            "cliente_id": self.cliente_id
        }

class Cita(db.Model):
    __tablename__ = 'cita'
    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.Date, nullable=False)
    hora = db.Column(db.Time, nullable=False)
    motivo = db.Column(db.String(255))
    
    # NUEVO: Tipo de servicio solicitado
    # Ej: 'control', 'vacunacion', 'cirugia', 'desparasitacion', 'baño', 'corte_uñas', 'cepillado'
    tipo_servicio = db.Column(db.String(100))
    
    # CAMBIO: El estado por defecto ahora es 'Solicitada'
    estado = db.Column(db.String(50), default='Solicitada') # Programada, Confirmada, Cancelada, Completada
    
    cliente_id = db.Column(db.Integer, db.ForeignKey('cliente.id'), nullable=False)
    mascota_id = db.Column(db.Integer, db.ForeignKey('mascota.id'), nullable=False)
    
    # CAMBIO: Se reemplaza veterinario_id por empleado_id
    empleado_id = db.Column(db.Integer, db.ForeignKey('empleado.id'), nullable=True) # Nullable, un admin la asigna

    # Relaciones
    cliente = db.relationship('Cliente', back_populates='citas')
    mascota = db.relationship('Mascota', back_populates='citas')
    # CAMBIO: Se actualiza la relación
    empleado = db.relationship('Empleado', back_populates='citas_asignadas')

    def to_dict(self):
        return {
            "id": self.id, "fecha": self.fecha.isoformat(), "hora": self.hora.isoformat(),
            "motivo": self.motivo, "estado": self.estado, "cliente_id": self.cliente_id,
            "tipo_servicio": self.tipo_servicio,
            "mascota_id": self.mascota_id, "empleado_id": self.empleado_id,
            "mascota_nombre": self.mascota.nombre if self.mascota else None,
            # CAMBIO: Se actualiza para reflejar el empleado
            "empleado_nombre": self.empleado.nombre if self.empleado else "Sin asignar"
        }

# MODELO VETERINARIO ELIMINADO

class Producto(db.Model):
    __tablename__ = 'producto'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.Text)
    precio = db.Column(db.Float, nullable=False)
    cantidad_stock = db.Column(db.Integer, nullable=False, default=0)
    imagen_url = db.Column(db.String(500), default='https://via.placeholder.com/400')
    factura_items = db.relationship('FacturaProducto', back_populates='producto')

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.nombre,
            "desc": self.descripcion,
            "price": self.precio,
            "stock": self.cantidad_stock,
            "imagen_url": self.imagen_url
        }

class Factura(db.Model):
    __tablename__ = 'factura'
    id = db.Column(db.Integer, primary_key=True)
    fecha_factura = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    monto_total = db.Column(db.Float, nullable=False)
    metodo_pago = db.Column(db.String(50))
    cliente_id = db.Column(db.Integer, db.ForeignKey('cliente.id'), nullable=False)
    
    cliente = db.relationship('Cliente', back_populates='facturas')
    items = db.relationship('FacturaProducto', back_populates='factura', cascade="all, delete-orphan")

class FacturaProducto(db.Model):
    __tablename__ = 'factura_producto'
    factura_id = db.Column(db.Integer, db.ForeignKey('factura.id'), primary_key=True)
    producto_id = db.Column(db.Integer, db.ForeignKey('producto.id'), primary_key=True)
    cantidad = db.Column(db.Integer, nullable=False)
    precio_unitario = db.Column(db.Float, nullable=False)

    factura = db.relationship('Factura', back_populates='items')
    producto = db.relationship('Producto', back_populates='factura_items')

class HistorialClinico(db.Model):
    __tablename__ = 'historial_clinico'
    id = db.Column(db.Integer, primary_key=True)
    fecha_registro = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    diagnostico = db.Column(db.Text)
    tratamiento = db.Column(db.Text)

    mascota_id = db.Column(db.Integer, db.ForeignKey('mascota.id'), unique=True, nullable=False)
    mascota = db.relationship('Mascota', back_populates='historial_clinico')
    vacunas = db.relationship('Vacuna', backref='historial_clinico', lazy=True, cascade="all, delete-orphan")

class Vacuna(db.Model):
    __tablename__ = 'vacuna'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    fecha_aplicacion = db.Column(db.Date, nullable=False)
    fecha_proxima = db.Column(db.Date)
    historial_id = db.Column(db.Integer, db.ForeignKey('historial_clinico.id'), nullable=False)

class Notificacion(db.Model):
    __tablename__ = 'notificacion'
    id = db.Column(db.Integer, primary_key=True)
    mensaje = db.Column(db.Text, nullable=False)
    fecha_envio = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    tipo = db.Column(db.String(50))
    leida = db.Column(db.Boolean, default=False)
    cliente_id = db.Column(db.Integer, db.ForeignKey('cliente.id'), nullable=False)
    
    cliente = db.relationship('Cliente', back_populates='notificaciones')