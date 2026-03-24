from flask import Flask,request,jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow
from decouple import config
from flask_cors import CORS

app = Flask(__name__)
#ACTIVAR FLASK_CORS
CORS(app)

#### CONFIGURACION DE SQLALCHEMY ####
app.app_context().push()
#1conexion a mysql local
#app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql://root:root@localhost:3306/db_g6'
#luego de hacer pruebas, conexion a DB render
#app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://userg6:JeUivDJmrPt7RAZe99LldeCWT7zAxc4W@dpg-d71bqjogjchc739dvm50-a.oregon-postgres.render.com/db_g6_dlt1'
#configurar conexion con variable de entorno
app.config['SQLALCHEMY_DATABASE_URI'] = config('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

### CREAMOS UNA CLASE QUE VA A CONVERTIRSE EN UNA TABLA SQL

class Housing(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    rooms = db.Column(db.Integer,nullable=False)
    price = db.Column(db.Double,nullable=True)
    
    def __init__(self,rooms):
        self.rooms = rooms
        
### CREAMOS UN ESQUEMA PAARA SERIALIZAR LOS DATOS
ma = Marshmallow(app)
class HousingSchema(ma.Schema):
    id = ma.Integer()
    rooms = ma.Integer()
    price = ma.Float()
    
## REGISTRAMOS LA TABLA EN LA BASE DE DATOS
db.create_all()
print('Tablas en base de datos creadas')


##### HOUSING ML ################
import joblib
import numpy as np
import sklearn

model = joblib.load('./model/model.pkl')
sc_x = joblib.load('./model/scaler_x.pkl')
sc_y = joblib.load('./model/scaler_y.pkl')

def predict_price(rooms):
    rooms_sc = sc_x.transform(np.array([[rooms]]))
    prediction = model.predict(rooms_sc)
    prediction_sc = sc_y.inverse_transform(prediction) * 1000
    price = round(float(prediction_sc[0][0]),2)
    return price



@app.route('/')
def index():
    context = {
        'title':'FLASK API VERSION 1.0',
        'message':'Bienvenido a mi API'
    }
    return jsonify(context)

@app.route('/housing_price',methods=['POST'])
def housing_price():
    rooms = request.json['rooms']
    price = predict_price(rooms)
    context = {
        'message':'precio predicho',
        'habitaciones': rooms,
        'precio': price
    }
    
    return jsonify(context)

###### RUTAS PARA HOUSING API
@app.route('/housing',methods=['POST'])
def set_data():
    rooms = request.json['rooms']
    price = predict_price(rooms)
    
    #registramos los datos en la tabla
    new_housing = Housing(rooms)
    new_housing.price = price
    db.session.add(new_housing)
    db.session.commit()  #insert into housing....
    
    data_schema = HousingSchema()
    
    context = data_schema.dump(new_housing)
    
    return jsonify(context)

@app.route('/housing',methods=['GET'])
#Consulta a la base de datos, llama clase housing y retorna en data
#la lista de casas. data_schema => para regresar json
def get_data():
    data = Housing.query.all() # select * from housing
    data_schema = HousingSchema(many=True)
    return jsonify(data_schema.dump(data))

@app.route('/housing/<int:id>',methods=['GET'])
#seleccionar 1 valor de la tabla, pero en json
def get_data_by_id(id):
    data = Housing.query.get(id) # select * from housing where id = id
    data_schema = HousingSchema()
    
    return jsonify(data_schema.dump(data)),200 if data else 404

@app.route('/housing/<int:id>',methods=['PUT'])
def update_data(id):
    data = Housing.query.get(id) #select * from housing where id = id
    if not data:
        context = {
            'message':'Registro no encontrado'
        }
        return jsonify(context),404
    
    rooms = request.json['rooms']
    price = predict_price(rooms)
    
    data.rooms = rooms
    data.price = price
    db.session.commit()
    
    data_schema = HousingSchema()
    
    return jsonify(data_schema.dump(data)),200

@app.route('/housing/<int:id>',methods=['DELETE'])
def delete_data(id):
    data = Housing.query.get(id)
    
    if not data:
        context = {
            'message':'Registro no encontrado'
        }
        return jsonify(context),404
    
    db.session.delete(data) #delete from housing
    db.session.commit()
    
    context = {
        'message':'Registro eliminado correctamente'
    }
    
    return jsonify(context),200

    
if __name__ == '__main__':
    app.run(debug=True)