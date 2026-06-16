import sqlite3
import os
from datetime import datetime

DATABASE_PATH = os.getenv("DATABASE_PATH", "database/adaptive_learning.db")


def get_db():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    # Students table
    c.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            enrolled_course TEXT NOT NULL DEFAULT 'Data Science',
            created_at TEXT DEFAULT (datetime('now')),
            last_active TEXT DEFAULT (datetime('now'))
        )
    """)

    # Skill nodes table
    c.execute("""
        CREATE TABLE IF NOT EXISTS skill_nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skill_name TEXT NOT NULL,
            topic TEXT NOT NULL,
            difficulty_level INTEGER NOT NULL DEFAULT 1,
            prerequisite_id INTEGER,
            FOREIGN KEY (prerequisite_id) REFERENCES skill_nodes(id)
        )
    """)

    # Student knowledge mastery table (Deep Knowledge Tracing state)
    c.execute("""
        CREATE TABLE IF NOT EXISTS student_mastery (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            skill_id INTEGER NOT NULL,
            mastery_score REAL NOT NULL DEFAULT 0.0,
            attempts INTEGER NOT NULL DEFAULT 0,
            correct INTEGER NOT NULL DEFAULT 0,
            last_updated TEXT DEFAULT (datetime('now')),
            UNIQUE(student_id, skill_id),
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (skill_id) REFERENCES skill_nodes(id)
        )
    """)

    # Quiz questions table
    c.execute("""
        CREATE TABLE IF NOT EXISTS quiz_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skill_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_answer TEXT NOT NULL,
            explanation TEXT,
            FOREIGN KEY (skill_id) REFERENCES skill_nodes(id)
        )
    """)

    # Student quiz attempts
    c.execute("""
        CREATE TABLE IF NOT EXISTS quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            skill_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            selected_answer TEXT NOT NULL,
            is_correct INTEGER NOT NULL DEFAULT 0,
            time_taken_seconds INTEGER DEFAULT 0,
            attempted_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (skill_id) REFERENCES skill_nodes(id),
            FOREIGN KEY (question_id) REFERENCES quiz_questions(id)
        )
    """)

    # Learning sessions (video/reading engagement)
    c.execute("""
        CREATE TABLE IF NOT EXISTS learning_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            skill_id INTEGER NOT NULL,
            session_type TEXT NOT NULL DEFAULT 'video',
            duration_minutes INTEGER DEFAULT 0,
            completion_percent REAL DEFAULT 0.0,
            notes TEXT,
            session_date TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (skill_id) REFERENCES skill_nodes(id)
        )
    """)

    # AI mentor conversations
    c.execute("""
        CREATE TABLE IF NOT EXISTS ai_conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            skill_context TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    # Alerts/interventions
    c.execute("""
        CREATE TABLE IF NOT EXISTS interventions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            alert_type TEXT NOT NULL,
            message TEXT NOT NULL,
            skill_id INTEGER,
            is_read INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    conn.commit()
    _seed_data(c)
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully.")


def _seed_data(c):
    # Seed skill nodes
    c.execute("SELECT COUNT(*) FROM skill_nodes")
    if c.fetchone()[0] > 0:
        return

    skills = [
        # Python Fundamentals
        ("Python Basics", "Python", 1, None),
        ("Data Types & Variables", "Python", 1, None),
        ("Control Flow & Loops", "Python", 2, 1),
        ("Functions & Scope", "Python", 2, 1),
        ("OOP Concepts", "Python", 3, 4),

        # Math & Statistics
        ("Descriptive Statistics", "Mathematics", 1, None),
        ("Probability Theory", "Mathematics", 2, 6),
        ("Linear Algebra Basics", "Mathematics", 2, None),
        ("Calculus Fundamentals", "Mathematics", 3, 8),

        # Data Manipulation
        ("NumPy Arrays", "Data Manipulation", 2, 2),
        ("Pandas DataFrames", "Data Manipulation", 2, 10),
        ("Data Cleaning Techniques", "Data Manipulation", 3, 11),

        # Machine Learning
        ("Supervised Learning", "Machine Learning", 3, 7),
        ("Unsupervised Learning", "Machine Learning", 3, 13),
        ("Model Evaluation Metrics", "Machine Learning", 3, 13),
        ("Feature Engineering", "Machine Learning", 4, 12),

        # Deep Learning
        ("Neural Networks Basics", "Deep Learning", 4, 9),
        ("CNN Architecture", "Deep Learning", 5, 17),
        ("RNN & LSTM", "Deep Learning", 5, 17),
        ("Transformers & Attention", "Deep Learning", 5, 19),
    ]

    for s in skills:
        c.execute(
            "INSERT INTO skill_nodes (skill_name, topic, difficulty_level, prerequisite_id) VALUES (?,?,?,?)",
            s
        )

    # Seed quiz questions
    questions = [
        # Python Basics (skill_id=1)
        (1, "What is the correct way to create a variable in Python?", "var x = 5", "x = 5", "int x = 5;", "x := 5", "B", "Python uses simple assignment with = operator."),
        (1, "Which of the following is a valid Python comment?", "// comment", "/* comment */", "# comment", "<!-- comment -->", "C", "Python uses # for single-line comments."),
        (1, "What does len() function return?", "Last element", "Length of object", "Type of object", "Sum of elements", "B", "len() returns the number of items in an object."),


        # Data Types & Variables (skill_id=2)
        (2, "Which data type stores text in Python?", "int", "float", "str", "bool", "C", "Strings (str) store text data."),
        (2, "What is the type of 3.14?", "int", "float", "str", "list", "B", "3.14 is a floating-point number."),
        (2, "Which value represents True or False?", "str", "bool", "float", "dict", "B", "Boolean values are True and False."),


        # Control Flow (skill_id=3)
        (3, "What keyword is used to exit a loop in Python?", "exit", "stop", "break", "end", "C", "break terminates the nearest enclosing loop."),
        (3, "Which loop is best for iterating over a list?", "while loop", "do-while loop", "for loop", "repeat loop", "C", "for loop is ideal for iterating over sequences."),

        # Functions (skill_id=4)
        (4, "What keyword defines a function in Python?", "function", "def", "func", "define", "B", "def keyword is used to define functions in Python."),
        (4, "What does *args allow in a function?", "Keyword arguments", "Variable positional arguments", "Default arguments", "No arguments", "B", "* args allows passing variable number of positional arguments."),


        # OOP Concepts (skill_id=5)
        (5, "Which keyword creates a class in Python?", "object", "define", "class", "struct", "C", "The class keyword defines a class."),
        (5, "What is an object?", "A function", "An instance of a class", "A variable", "A loop", "B", "Objects are instances of classes."),
        (5, "Which concept allows code reuse?", "Inheritance", "Looping", "Casting", "Indexing", "A", "Inheritance enables code reuse."),

        # Descriptive Statistics (skill_id=6)
        (6, "Which measure represents the middle value in a sorted dataset?", "Mean", "Mode", "Median", "Range", "C", "Median is the middle value when data is sorted."),
        (6, "Standard deviation measures:", "Central tendency", "Data spread/variability", "Data frequency", "Data rank", "B", "Standard deviation measures how spread out values are."),



        # Probability Theory (skill_id=7)
        (7, "Probability values range between:", "0 and 1", "1 and 100", "-1 and 1", "0 and 10", "A", "Probability ranges from 0 to 1."),
        (7, "A probability of 1 means:", "Impossible event", "Likely event", "Certain event", "Random event", "C", "Probability 1 means certainty."),
        (7, "What is the probability of a fair coin landing heads?", "0.25", "0.5", "0.75", "1", "B", "A fair coin has equal chance of heads or tails."),


        # Linear Algebra Basics (skill_id=8)
        (8, "What is a matrix?", "A single number", "A table of numbers arranged in rows and columns", "A graph", "A function", "B", "Matrices contain values arranged in rows and columns."),
        (8, "A vector is:", "A single value", "A collection of values with magnitude and direction", "A loop", "A database", "B", "Vectors are fundamental linear algebra objects."),
        (8, "Which operation combines two matrices?", "Matrix multiplication", "Sorting", "Filtering", "Grouping", "A", "Matrix multiplication combines matrices."),

        # Calculus Fundamentals (skill_id=9)
        (9, "Derivatives measure:", "Rate of change", "Area", "Probability", "Distance only", "A", "Derivatives represent rates of change."),
        (9, "Integrals are commonly used to find:", "Area under a curve", "Matrix size", "Probability only", "Vector length", "A", "Integrals calculate accumulated quantities."),
        (9, "What is the derivative of x²?", "x", "2x", "x²", "2", "B", "The derivative of x² is 2x."),              
                        
        # Supervised Learning (skill_id=13)
        (13, "Which algorithm is used for binary classification?", "K-Means", "Linear Regression", "Logistic Regression", "PCA", "C", "Logistic Regression is a classic binary classification algorithm."),
        (13, "Overfitting occurs when a model:", "Has high bias", "Performs well on training but poorly on test data", "Has low variance", "Is underfitted", "B", "Overfitting means the model memorizes training data but fails to generalize."),

        # Neural Networks (skill_id=17)
        (17, "What is an activation function in neural networks?", "A learning rate", "A function to introduce non-linearity", "A loss function", "A weight initializer", "B", "Activation functions introduce non-linearity allowing networks to learn complex patterns."),
        (17, "Which activation function is most commonly used in hidden layers?", "Sigmoid", "Tanh", "ReLU", "Softmax", "C", "ReLU (Rectified Linear Unit) is widely used due to its simplicity and effectiveness."),
    
    
        # NumPy Arrays (skill_id=10)
        (10, "Which library provides ndarray objects?", "Pandas", "NumPy", "Matplotlib", "Scikit-Learn", "B", "NumPy provides ndarray objects."),
        (10, "Which function creates a NumPy array?", "array()", "np.array()", "numpy()", "create_array()", "B", "np.array() creates NumPy arrays."),
        (10, "What is the main advantage of NumPy arrays?", "Faster numerical computation", "Better graphics", "Database support", "Networking", "A", "NumPy arrays are optimized for numerical operations."),
            

        # Pandas DataFrames (skill_id=11)
        (11, "Which Pandas object stores tabular data?", "Series", "DataFrame", "Array", "Tuple", "B", "DataFrame stores rows and columns."),
        (11, "Which function reads a CSV file?", "read_csv()", "load_csv()", "csv_read()", "open_csv()", "A", "pd.read_csv() loads CSV files."),
        (11, "Which method displays the first 5 rows?", "top()", "show()", "head()", "preview()", "C", "head() displays initial rows."),
            
            
        # Data Cleaning Techniques (skill_id=12)
        (12, "Which method removes missing values?", "dropna()", "clean()", "remove()", "fill()", "A", "dropna() removes rows with missing values."),
        (12, "Which method replaces missing values?", "replace()", "fillna()", "cleanna()", "setna()", "B", "fillna() replaces null values."),
        (12, "What is data cleaning?", "Creating charts", "Removing errors and inconsistencies", "Training models", "Storing data", "B", "Data cleaning improves data quality."),
                    
        # Unsupervised Learning (skill_id=14)
        (14, "Which algorithm is used for clustering?", "Logistic Regression", "K-Means", "Linear Regression", "Decision Tree", "B", "K-Means is a clustering algorithm."),
        (14, "Unsupervised learning uses:", "Labeled data", "Unlabeled data", "Only images", "Only text", "B", "Unsupervised learning works with unlabeled data."),
        (14, "Which technique reduces dimensionality?", "PCA", "CNN", "RNN", "Random Forest", "A", "PCA reduces dimensionality."),           
            
    
        # Model Evaluation Metrics (skill_id=15)
        (15, "Accuracy measures:", "Correct predictions", "Training speed", "Memory usage", "Dataset size", "A", "Accuracy measures prediction correctness."),
        (15, "Precision focuses on:", "False negatives", "Positive predictions", "Training data", "Features", "B", "Precision evaluates positive prediction quality."),
        (15, "F1 Score combines:", "Precision and Recall", "Accuracy and Loss", "Speed and Memory", "Bias and Variance", "A", "F1 balances precision and recall."),
            
    
        # Feature Engineering (skill_id=16)
        (16, "Feature engineering means:", "Creating useful features", "Deleting datasets", "Training models", "Deploying models", "A", "Feature engineering improves model performance."),
        (16, "One-hot encoding is used for:", "Numerical variables", "Categorical variables", "Images", "Audio", "B", "One-hot encoding converts categories into vectors."),
        (16, "Feature scaling helps:", "Model convergence", "Data collection", "Storage", "Visualization", "A", "Scaling improves optimization."),
            
    
        # CNN Architecture (skill_id=18)
        (18, "CNN stands for:", "Convolutional Neural Network", "Computer Neural Network", "Connected Neural Network", "Central Neural Network", "A", "CNN means Convolutional Neural Network."),
        (18, "CNNs are commonly used for:", "Image processing", "Databases", "Networking", "Operating systems", "A", "CNNs excel at image tasks."),
        (18, "Pooling layers are used to:", "Reduce dimensions", "Increase memory", "Train faster", "Store images", "A", "Pooling reduces feature map size."),
            
    
    
        # RNN & LSTM (skill_id=19)
        (19, "RNN is best for:", "Sequential data", "Images", "Databases", "Graphs", "A", "RNNs process sequences."),
        (19, "LSTM solves:", "Vanishing gradients", "Overfitting", "Data cleaning", "Feature scaling", "A", "LSTMs address long-term dependency issues."),
        (19, "Typical RNN application:", "Language modeling", "Image resizing", "Database indexing", "Data storage", "A", "RNNs are common in NLP."),
            
            # Transformers & Attention (skill_id=20)
        (20, "Transformers rely on:", "Attention mechanism", "Pooling only", "Decision trees", "Gradient boosting", "A", "Attention is the core idea behind transformers."),
        (20, "Which model uses transformers?", "GPT", "K-Means", "SVM", "Linear Regression", "A", "GPT is transformer-based."),
        (20, "Attention helps models:", "Focus on relevant information", "Reduce storage", "Create databases", "Compress files", "A", "Attention allows focusing on important inputs."),
            
            
            
    
    ]


    for q in questions:
        c.execute("""
            INSERT INTO quiz_questions (skill_id, question, option_a, option_b, option_c, option_d, correct_answer, explanation)
            VALUES (?,?,?,?,?,?,?,?)
        """, q)

    print("✅ Seed data inserted.")


if __name__ == "__main__":
    init_db()
