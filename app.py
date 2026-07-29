from flask import Flask, render_template, request, redirect, url_for, session
from database import init_db, mysql

app = Flask(__name__)
app.secret_key = 'gestion_stock_2025'

init_db(app)

# ========== PAGE DE CONNEXION ==========
@app.route('/', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['mot_de_passe']
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM UTILISATEUR WHERE email=%s AND mot_de_passe=%s", (email, password))
        user = cur.fetchone()
        cur.close()
        if user:
            session['user_id'] = user[0]
            session['user_nom'] = user[1]
            return redirect(url_for('dashboard'))
        else:
            error = 'Email ou mot de passe incorrect'
    return render_template('login.html', error=error)

# ========== DASHBOARD ==========
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) FROM PRODUIT")
    nb_produits = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM MOUVEMENT_STOCK")
    nb_mouvements = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM MOUVEMENT_STOCK WHERE type_mouvement='entrée'")
    nb_entrees = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM MOUVEMENT_STOCK WHERE type_mouvement='sortie'")
    nb_sorties = cur.fetchone()[0]
    cur.close()
    return render_template('dashboard.html',
        nb_produits=nb_produits,
        nb_mouvements=nb_mouvements,
        nb_entrees=nb_entrees,
        nb_sorties=nb_sorties
    )

# ========== PRODUITS ==========
@app.route('/produits')
def produits():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM PRODUIT")
    liste_produits = cur.fetchall()
    cur.close()
    return render_template('produits.html', produits=liste_produits)

@app.route('/produits/ajouter', methods=['GET', 'POST'])
def ajouter_produit():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        nom = request.form['nom_produit']
        prix = request.form['prix']
        description = request.form['description']
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO PRODUIT (nom_produit, prix, description) VALUES (%s, %s, %s)", (nom, prix, description))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('produits'))
    return render_template('ajouter_produit.html')

@app.route('/produits/modifier/<int:id>', methods=['GET', 'POST'])
def modifier_produit(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        nom = request.form['nom_produit']
        prix = request.form['prix']
        description = request.form['description']
        cur.execute("UPDATE PRODUIT SET nom_produit=%s, prix=%s, description=%s WHERE id_produit=%s", (nom, prix, description, id))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('produits'))
    cur.execute("SELECT * FROM PRODUIT WHERE id_produit=%s", (id,))
    produit = cur.fetchone()
    cur.close()
    return render_template('modifier_produit.html', produit=produit)

@app.route('/produits/supprimer/<int:id>')
def supprimer_produit(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM PRODUIT WHERE id_produit=%s", (id,))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('produits'))

# ========== MOUVEMENTS ==========
@app.route('/mouvements')
def mouvements():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT m.id_mouvement, p.nom_produit, m.type_mouvement, 
               m.quantite, m.date_mouvement, u.nom
        FROM MOUVEMENT_STOCK m
        JOIN PRODUIT p ON m.id_produit = p.id_produit
        JOIN UTILISATEUR u ON m.id_utilisateur = u.id_utilisateur
        ORDER BY m.date_mouvement DESC
    """)
    liste_mouvements = cur.fetchall()
    cur.close()
    return render_template('mouvements.html', mouvements=liste_mouvements)

@app.route('/mouvements/ajouter', methods=['GET', 'POST'])
def ajouter_mouvement():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    if request.method == 'POST':
        type_mvt = request.form['type_mouvement']
        quantite = request.form['quantite']
        id_produit = request.form['id_produit']
        cur.execute("INSERT INTO MOUVEMENT_STOCK (type_mouvement, quantite, id_produit, id_utilisateur) VALUES (%s, %s, %s, %s)",
                    (type_mvt, quantite, id_produit, session['user_id']))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('mouvements'))
    cur.execute("SELECT id_produit, nom_produit FROM PRODUIT")
    produits = cur.fetchall()
    cur.close()
    return render_template('ajouter_mouvement.html', produits=produits)

# ========== HISTORIQUE ==========
@app.route('/historique')
def historique():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    recherche = request.args.get('recherche', '')
    type_filtre = request.args.get('type', '')
    cur = mysql.connection.cursor()
    query = """
        SELECT m.id_mouvement, p.nom_produit, m.type_mouvement,
               m.quantite, m.date_mouvement, u.nom
        FROM MOUVEMENT_STOCK m
        JOIN PRODUIT p ON m.id_produit = p.id_produit
        JOIN UTILISATEUR u ON m.id_utilisateur = u.id_utilisateur
        WHERE p.nom_produit LIKE %s
    """
    params = [f'%{recherche}%']
    if type_filtre:
        query += " AND m.type_mouvement = %s"
        params.append(type_filtre)
    query += " ORDER BY m.date_mouvement DESC"
    cur.execute(query, params)
    liste_mouvements = cur.fetchall()
    cur.close()
    return render_template('historique.html',
        mouvements=liste_mouvements,
        recherche=recherche,
        type_filtre=type_filtre
    )

# ========== DECONNEXION ==========
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)