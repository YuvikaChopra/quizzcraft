import streamlit as st
import google.generativeai as genai
import PyPDF2
import io
import json
import random
from datetime import datetime
import base64
import re
from collections import Counter

# Configure page
st.set_page_config(
    page_title="QuizCraft: AI-Powered Automatic Quiz",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for beautiful styling
st.markdown("""
<style>
    /* Main background with gradient */
    .stApp {
        background: linear-gradient(135deg, #667eea 0%, #00008B 100%);
        color: white;
    }
    
    /* Header styling */
    .main-header {
        text-align: center;
        padding: 2rem 0;
        background: linear-gradient(45deg, #ff6b6b, #4ecdc4, #45b7d1, #96ceb4, #feca57);
        background-size: 400% 400%;
        animation: gradientShift 3s ease infinite;
        border-radius: 20px;
        margin-bottom: 2rem;
        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
    }
    
    @keyframes gradientShift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    
    .main-title {
        font-size: 3.5rem;
        font-weight: bold;
        margin: 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
    }
    
    .subtitle {
        font-size: 1.2rem;
        margin-top: 0.5rem;
        opacity: 0.9;
    }
    
    /* Card styling */
    .quiz-card {
        background: rgba(255,255,255,0.1);
        backdrop-filter: blur(10px);
        border-radius: 20px;
        padding: 2rem;
        margin: 1rem 0;
        border: 1px solid rgba(255,255,255,0.2);
        box-shadow: 0 8px 32px rgba(0,0,0,0.3);
    }
    
    .question-card {
        background: linear-gradient(135deg, #ff9a9e 0%, #fecfef 50%, #fecfef 100%);
        border-radius: 15px;
        padding: 1.5rem;
        margin: 1rem 0;
        color: #2d3436;
        box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        transform: translateY(0);
        transition: transform 0.3s ease;
    }
    
    .question-card:hover {
        transform: translateY(-5px);
    }
    
    .correct-answer {
        background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%);
        border-left: 5px solid #00b894;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    
    .wrong-answer {
        background: linear-gradient(135deg, #ff9a9e 0%, #fad0c4 100%);
        border-left: 5px solid #e17055;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    
    .explanation-box {
        background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
        color: #2d3436;
        border-left: 4px solid #fdcb6e;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(45deg, #667eea, #764ba2);
        color: white;
        border: none;
        border-radius: 25px;
        padding: 0.7rem 2rem;
        font-weight: bold;
        font-size: 1.1rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6);
    }
    
    /* File uploader styling */
    .stFileUploader > div > div > div > button {
        background: linear-gradient(45deg, #ff6b6b, #ee5a24);
        color: white;
        border: none;
        border-radius: 15px;
    }
    
    /* Progress bar */
    .stProgress > div > div > div > div {
        background: linear-gradient(45deg, #00cec9, #55a3ff);
    }
    
    /* Radio buttons */
    .stRadio > div {
        background: rgba(255,255,255,0.1);
        border-radius: 10px;
        padding: 1rem;
        backdrop-filter: blur(5px);
    }
    
    /* Success/Error messages */
    .stSuccess {
        background: linear-gradient(135deg, #00b894, #00cec9);
        border-radius: 10px;
    }
    
    .stError {
        background: linear-gradient(135deg, #e17055, #ff7675);
        border-radius: 10px;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    .floating-stats {
        position: fixed;
        top: 20px;
        right: 20px;
        background: rgba(255,255,255,0.1);
        backdrop-filter: blur(10px);
        border-radius: 15px;
        padding: 1rem;
        z-index: 999;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'current_page' not in st.session_state:
    st.session_state.current_page = 'upload'
if 'questions' not in st.session_state:
    st.session_state.questions = []
if 'user_answers' not in st.session_state:
    st.session_state.user_answers = {}
if 'quiz_submitted' not in st.session_state:
    st.session_state.quiz_submitted = False
if 'quiz_results' not in st.session_state:
    st.session_state.quiz_results = {}
if 'pdf_text' not in st.session_state:
    st.session_state.pdf_text = ""
if 'quiz_config' not in st.session_state:
    st.session_state.quiz_config = {}

# Configure Gemini API
def init_gemini():
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        st.error("⚠️ Please add your Gemini API key to Streamlit secrets or environment variables")
        return False
    genai.configure(api_key=api_key)
    return True

def extract_text_from_pdf(pdf_file):
    """Extract text from uploaded PDF file"""
    try:
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_file.read()))
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        st.error(f"Error reading PDF: {str(e)}")
        return None

def debug_gemini_response(response_text, questions_data):
    """Debug helper to log Gemini responses"""
    with st.expander("🔍 Debug Gemini Response (click to expand)"):
        st.text_area("Raw Response:", response_text[:1000], height=100)
        if questions_data:
            st.json(questions_data[0] if questions_data else {})
        else:
            st.error("No valid questions generated")

def validate_questions(questions):
    """Validate and clean generated questions"""
    validated = []
    
    for q in questions:
        try:
            # Check required fields
            if not all(key in q for key in ['question', 'options', 'correct_answer', 'explanation']):
                continue
            
            # Check options format
            options = q['options']
            if not isinstance(options, dict) or len(options) != 4:
                continue
            
            # Check if all options A, B, C, D exist
            if not all(opt in options for opt in ['A', 'B', 'C', 'D']):
                continue
            
            # Check correct answer is valid
            if q['correct_answer'] not in ['A', 'B', 'C', 'D']:
                continue
            
            # Check for generic/placeholder text in options
            option_texts = list(options.values())
            generic_patterns = [
                r'Alternative \d+', r'Option \d+', r'Choice \d+',
                r'Answer [A-D]', r'None of the above', r'All of the above'
            ]
            
            has_generic = False
            for option_text in option_texts:
                for pattern in generic_patterns:
                    if re.search(pattern, str(option_text), re.IGNORECASE):
                        has_generic = True
                        break
                if has_generic:
                    break
            
            if has_generic:
                continue  # Skip questions with generic options
            
            # Check for minimum content length
            if len(q['question']) < 10 or any(len(str(opt)) < 3 for opt in option_texts):
                continue
            
            validated.append(q)
            
        except Exception:
            continue  # Skip malformed questions
    
    return validated

def generate_questions_with_gemini(text, num_questions, specific_topic=""):
    """Enhanced Gemini question generator with better error handling"""
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        topic_instruction = f" Focus specifically on: {specific_topic}." if specific_topic else ""
        
        prompt = f"""
        Based on the following text, create exactly {num_questions} multiple-choice questions (MCQs).{topic_instruction}
        
        CRITICAL REQUIREMENTS:
        1. Each question MUST have exactly 4 options (A, B, C, D)
        2. All options must be plausible and related to the content
        3. Only one correct answer per question
        4. Make distractors (wrong options) believable but clearly incorrect
        5. Include detailed explanation for correct answer
        6. Questions should test comprehension, not just recall
        7. NEVER use generic options like "Alternative X", "Option X", "Choice X"
        
        RESPONSE FORMAT - Return ONLY valid JSON, no extra text:
        [
            {{
                "question": "Clear, specific question text",
                "options": {{
                    "A": "Meaningful option A text based on content",
                    "B": "Meaningful option B text based on content", 
                    "C": "Meaningful option C text based on content",
                    "D": "Meaningful option D text based on content"
                }},
                "correct_answer": "A",
                "explanation": "Detailed explanation with context from the text"
            }}
        ]
        
        Text content (first 6000 characters):
        {text[:6000]}
        
        Remember: Return ONLY the JSON array, no markdown formatting or extra text.
        """
        
        response = model.generate_content(prompt)
        response_text = response.text.strip()
        
        # Enhanced JSON cleaning
        if '```json' in response_text:
            start = response_text.find('```json') + 7
            end = response_text.rfind('```')
            response_text = response_text[start:end].strip()
        elif '```' in response_text:
            response_text = response_text.strip('```').strip()
        
        # Remove any leading/trailing non-JSON text
        if not response_text.startswith('['):
            bracket_start = response_text.find('[')
            if bracket_start != -1:
                response_text = response_text[bracket_start:]
        
        if not response_text.endswith(']'):
            bracket_end = response_text.rfind(']')
            if bracket_end != -1:
                response_text = response_text[:bracket_end + 1]
        
        # Parse JSON
        questions = json.loads(response_text)
        
        # Validate questions
        validated_questions = validate_questions(questions)
        
        # Debug output
        debug_gemini_response(response_text, validated_questions)
        
        if len(validated_questions) < num_questions // 2:  # If we get less than half requested
            st.warning(f"⚠️ Gemini only generated {len(validated_questions)} valid questions. Using enhanced fallback for the rest.")
            return None  # Trigger fallback
        
        return validated_questions
        
    except json.JSONDecodeError as e:
        st.error(f"JSON parsing error: {str(e)}")
        st.error(f"Raw response: {response_text[:500]}...")
        return None
    except Exception as e:
        st.error(f"Gemini API error: {str(e)}")
        return None

def generate_enhanced_fallback_questions(text, num_questions, specific_topic=""):
    """Enhanced fallback with meaningful options"""
    try:
        # Extract key terms and concepts
        sentences = [s.strip() for s in text.split('.') if len(s.strip()) > 30]
        paragraphs = [p.strip() for p in text.split('\n\n') if len(p.strip()) > 100]
        
        # Extract potential answers (nouns, important terms)
        words = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)  # Capitalized terms
        numbers = re.findall(r'\b\d+(?:\.\d+)?\b', text)  # Numbers
        
        # Get most common terms for distractors
        word_freq = Counter(words)
        common_terms = [term for term, count in word_freq.most_common(50) if count > 1]
        
        questions = []
        used_sentences = set()
        
        for i in range(min(num_questions, len(sentences))):
            sentence = sentences[i]
            
            if sentence in used_sentences or len(sentence.split()) < 8:
                continue
                
            used_sentences.add(sentence)
            
            # Try different question types
            question_data = None
            
            # Type 1: Fill in the blank with key terms
            key_terms = [word for word in sentence.split() if word in common_terms]
            if key_terms:
                target_term = random.choice(key_terms)
                question_text = sentence.replace(target_term, "_____")
                
                # Generate realistic distractors
                distractors = [term for term in common_terms if term != target_term]
                random.shuffle(distractors)
                distractors = distractors[:3]
                
                if len(distractors) >= 3:
                    all_options = [target_term] + distractors
                    random.shuffle(all_options)
                    
                    option_labels = ['A', 'B', 'C', 'D']
                    options = {option_labels[j]: all_options[j] for j in range(4)}
                    correct_answer = None
                    
                    for label, option in options.items():
                        if option == target_term:
                            correct_answer = label
                            break
                    
                    question_data = {
                        "question": f"Fill in the blank: {question_text}",
                        "options": options,
                        "correct_answer": correct_answer,
                        "explanation": f"The correct answer is '{target_term}' as it appears in the original context of the text."
                    }
            
            # Type 2: True/False converted to MCQ
            if not question_data and len(sentence.split()) > 10:
                # Create a statement question
                question_text = f"According to the text, which statement is correct?"
                
                # Original statement (correct)
                correct_statement = sentence
                
                # Generate variations (incorrect)
                words_in_sentence = sentence.split()
                if len(words_in_sentence) > 5:
                    # Create variations by changing key words
                    variations = []
                    
                    # Variation 1: Change a key term
                    if common_terms:
                        var1 = sentence
                        for term in common_terms:
                            if term in sentence:
                                other_terms = [t for t in common_terms if t != term]
                                if other_terms:
                                    var1 = sentence.replace(term, random.choice(other_terms), 1)
                                    break
                        variations.append(var1)
                    
                    # Variation 2: Add negation or change meaning
                    var2 = sentence.replace(" is ", " is not ", 1) if " is " in sentence else sentence.replace(" are ", " are not ", 1)
                    if var2 != sentence:
                        variations.append(var2)
                    
                    # Variation 3: Change numbers if present
                    if numbers:
                        var3 = sentence
                        for num in numbers:
                            if num in sentence:
                                try:
                                    new_num = str(int(float(num)) + random.randint(1, 10))
                                    var3 = sentence.replace(num, new_num, 1)
                                    break
                                except:
                                    pass
                        variations.append(var3)
                    
                    # Ensure we have enough options
                    while len(variations) < 3:
                        variations.append(f"This statement is not supported by the text.")
                    
                    all_options = [correct_statement] + variations[:3]
                    random.shuffle(all_options)
                    
                    option_labels = ['A', 'B', 'C', 'D']
                    options = {option_labels[j]: all_options[j] for j in range(4)}
                    
                    correct_answer = None
                    for label, option in options.items():
                        if option == correct_statement:
                            correct_answer = label
                            break
                    
                    question_data = {
                        "question": question_text,
                        "options": options,
                        "correct_answer": correct_answer,
                        "explanation": f"This statement appears directly in the source text and is therefore correct."
                    }
            
            # Type 3: Definition-based questions
            if not question_data:
                # Look for definitions or explanations
                if " is " in sentence or " are " in sentence or " means " in sentence:
                    parts = sentence.split(" is " if " is " in sentence else (" are " if " are " in sentence else " means "))
                    if len(parts) == 2:
                        term = parts[0].strip()
                        definition = parts[1].strip()
                        
                        question_text = f"What is {term}?"
                        
                        # Generate alternative definitions
                        other_definitions = [
                            "A type of software application",
                            "A mathematical formula",
                            "A historical event",
                            "A scientific principle"
                        ]
                        
                        # Try to make more contextual distractors
                        if "software" in text.lower() or "computer" in text.lower():
                            other_definitions = [
                                "A programming language",
                                "A database system", 
                                "A network protocol"
                            ]
                        elif "history" in text.lower() or "war" in text.lower():
                            other_definitions = [
                                "A military strategy",
                                "A peace treaty",
                                "A historical document"
                            ]
                        
                        all_options = [definition] + other_definitions[:3]
                        random.shuffle(all_options)
                        
                        option_labels = ['A', 'B', 'C', 'D']
                        options = {option_labels[j]: all_options[j] for j in range(4)}
                        
                        correct_answer = None
                        for label, option in options.items():
                            if option == definition:
                                correct_answer = label
                                break
                        
                        question_data = {
                            "question": question_text,
                            "options": options,
                            "correct_answer": correct_answer,
                            "explanation": f"According to the text, {term} is defined as: {definition}"
                        }
            
            if question_data:
                questions.append(question_data)
        
        return questions
    
    except Exception as e:
        st.error(f"Enhanced fallback failed: {str(e)}")
        return generate_basic_fallback_questions(text, num_questions)

def generate_basic_fallback_questions(text, num_questions):
    """Basic fallback when all else fails"""
    sentences = [s.strip() for s in text.split('.') if len(s.strip()) > 50]
    questions = []
    
    for i in range(min(num_questions, len(sentences))):
        sentence = sentences[i]
        words = sentence.split()
        
        if len(words) > 8:
            # Find the most important word (longest non-common word)
            important_words = [w for w in words if len(w) > 4 and w.lower() not in ['the', 'this', 'that', 'with', 'from', 'they', 'were', 'been', 'have', 'will', 'would', 'could', 'should']]
            
            if important_words:
                important_word = max(important_words, key=len)
                question_text = sentence.replace(important_word, "_____")
                
                # Generate more believable distractors
                similar_length_words = [w for w in words if abs(len(w) - len(important_word)) <= 2 and w != important_word]
                
                if len(similar_length_words) >= 3:
                    distractors = random.sample(similar_length_words, 3)
                else:
                    # Generate contextual distractors
                    if "technology" in text.lower():
                        distractors = ["system", "method", "process"]
                    elif "history" in text.lower():
                        distractors = ["event", "period", "leader"]
                    else:
                        distractors = ["concept", "element", "factor"]
                
                all_options = [important_word] + distractors[:3]
                random.shuffle(all_options)
                
                option_labels = ['A', 'B', 'C', 'D']
                options = {option_labels[j]: all_options[j] for j in range(4)}
                
                correct_answer = None
                for label, option in options.items():
                    if option == important_word:
                        correct_answer = label
                        break
                
                questions.append({
                    "question": f"Complete the sentence: {question_text}",
                    "options": options,
                    "correct_answer": correct_answer,
                    "explanation": f"The word '{important_word}' correctly completes this sentence based on the source text."
                })
    
    return questions

def create_download_content(questions, include_answers=True):
    """Create downloadable content"""
    content = f"# QuizCraft Generated Quiz\nGenerated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    
    for i, q in enumerate(questions, 1):
        content += f"## Question {i}\n{q['question']}\n\n"
        for option, text in q['options'].items():
            marker = "✓ " if include_answers and option == q['correct_answer'] else ""
            content += f"{option}. {marker}{text}\n"
        
        if include_answers:
            content += f"\n**Correct Answer:** {q['correct_answer']}\n"
            content += f"**Explanation:** {q['explanation']}\n"
        
        content += "\n" + "="*50 + "\n\n"
    
    return content

def main():
    # Header
    st.markdown("""
    <div class="main-header">
        <h1 class="main-title">🎯 QuizCraft</h1>
        <p class="subtitle">AI-Powered Automatic Quiz Generator</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Initialize Gemini
    if not init_gemini():
        return
    
    # Page routing
    if st.session_state.current_page == 'upload':
        upload_page()
    elif st.session_state.current_page == 'quiz':
        quiz_page()

def upload_page():
    """First page - PDF upload and configuration"""
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown('<div class="quiz-card">', unsafe_allow_html=True)
        
        st.markdown("### 📄 Upload Your PDF Document")
        pdf_file = st.file_uploader(
            "Choose a PDF file",
            type=['pdf'],
            help="Upload a PDF document to generate quiz questions from"
        )
        
        if pdf_file:
            with st.spinner("🔄 Extracting text from PDF..."):
                pdf_text = extract_text_from_pdf(pdf_file)
                if pdf_text:
                    st.session_state.pdf_text = pdf_text
                    st.success(f"✅ Successfully extracted {len(pdf_text)} characters from PDF!")
                    
                    # Preview text
                    with st.expander("📖 Preview extracted text"):
                        st.text_area("PDF Content Preview", pdf_text[:1000] + "...", height=200, disabled=True)
        
        st.markdown("### ⚙️ Quiz Configuration")
        
        col_a, col_b = st.columns(2)
        
        with col_a:
            num_questions = st.slider(
                "🎯 Number of Questions",
                min_value=5,
                max_value=50,
                value=10,
                step=5,
                help="Select how many questions you want in your quiz"
            )
        
        with col_b:
            difficulty = st.selectbox(
                "📊 Difficulty Level",
                ["Mixed", "Easy", "Medium", "Hard"],
                help="Choose the difficulty level for questions"
            )
        
        specific_topic = st.text_input(
            "🎪 Specific Topic (Optional)",
            placeholder="e.g., Machine Learning, History of Rome, etc.",
            help="Leave blank for questions from entire document"
        )
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Generate button
        if st.button("🚀 Generate Quiz", use_container_width=True):
            if not st.session_state.pdf_text:
                st.error("❌ Please upload a PDF first!")
                return
            
            # Store configuration
            st.session_state.quiz_config = {
                'num_questions': num_questions,
                'difficulty': difficulty,
                'specific_topic': specific_topic
            }
            
            with st.spinner("🤖 AI is crafting your quiz... This may take a moment!"):
                progress_bar = st.progress(0)
                
                # Generate questions
                progress_bar.progress(30)
                questions = generate_questions_with_gemini(
                    st.session_state.pdf_text,
                    num_questions,
                    specific_topic
                )
                
                progress_bar.progress(70)
                
                # Enhanced fallback if Gemini fails
                if not questions:
                    st.warning("🔄 Gemini API failed, using enhanced fallback generator...")
                    questions = generate_enhanced_fallback_questions(
                        st.session_state.pdf_text,
                        num_questions,
                        specific_topic
                    )
                
                progress_bar.progress(100)
                
                if questions:
                    # Shuffle questions for variety
                    random.shuffle(questions)
                    st.session_state.questions = questions
                    st.session_state.current_page = 'quiz'
                    st.session_state.quiz_submitted = False
                    st.session_state.user_answers = {}
                    st.session_state.quiz_results = {}
                    st.rerun()
                else:
                    st.error("❌ Failed to generate questions. Please try again with a different PDF.")

def quiz_page():
    """Second page - Quiz interface"""
    
    # Top controls
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    
    with col1:
        st.markdown(f"### 📝 Quiz Ready! ({len(st.session_state.questions)} questions)")
    
    with col2:
        if st.button("🔄 Reorder Questions"):
            random.shuffle(st.session_state.questions)
            st.rerun()
    
    with col3:
        if st.button("🔙 Back to Upload"):
            st.session_state.current_page = 'upload'
            st.rerun()
    
    with col4:
        if st.button("🎲 Retry Test"):
            # Generate new questions
            with st.spinner("🤖 Generating new questions..."):
                new_questions = generate_questions_with_gemini(
                    st.session_state.pdf_text,
                    st.session_state.quiz_config['num_questions'],
                    st.session_state.quiz_config['specific_topic']
                )
                
                if new_questions:
                    random.shuffle(new_questions)
                    st.session_state.questions = new_questions
                    st.session_state.quiz_submitted = False
                    st.session_state.user_answers = {}
                    st.session_state.quiz_results = {}
                    st.rerun()
                else:
                    # Use enhanced fallback
                    new_questions = generate_enhanced_fallback_questions(
                        st.session_state.pdf_text,
                        st.session_state.quiz_config['num_questions'],
                        st.session_state.quiz_config['specific_topic']
                    )
                    if new_questions:
                        random.shuffle(new_questions)
                        st.session_state.questions = new_questions
                        st.session_state.quiz_submitted = False
                        st.session_state.user_answers = {}
                        st.session_state.quiz_results = {}
                        st.rerun()
    
    # Quiz form
    if not st.session_state.quiz_submitted:
        with st.form("quiz_form"):
            st.markdown("### 🎯 Answer the Questions")
            
            for i, question in enumerate(st.session_state.questions):
                st.markdown('<div class="question-card">', unsafe_allow_html=True)
                
                st.markdown(f"**Question {i+1}:** {question['question']}")
                
                # Radio buttons for options
                user_answer = st.radio(
                    f"Select your answer for Question {i+1}:",
                    list(question['options'].keys()),
                    format_func=lambda x: f"{x}. {question['options'][x]}",
                    key=f"q_{i}",
                    index=None  # No default selection
                )
                
                if user_answer:
                    st.session_state.user_answers[i] = user_answer
                
                st.markdown('</div>', unsafe_allow_html=True)
            
            submit_col1, submit_col2 = st.columns([1, 1])
            
            with submit_col1:
                submitted = st.form_submit_button("📊 Submit Quiz", use_container_width=True)
            
            with submit_col2:
                download_questions = st.form_submit_button("📥 Download Questions Only", use_container_width=True)
        
        # MOVED OUTSIDE THE FORM - THIS FIXES THE ERROR
        if download_questions:
            content = create_download_content(st.session_state.questions, include_answers=False)
            st.download_button(
                label="📥 Download Quiz Questions",
                data=content,
                file_name=f"quiz_questions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
                key="download_questions_only"
            )
        
        if submitted:
            # Check if all questions are answered
            unanswered = len(st.session_state.questions) - len(st.session_state.user_answers)
            if unanswered > 0:
                st.error(f"❌ Please answer all questions! {unanswered} question(s) remaining.")
            else:
                st.session_state.quiz_submitted = True
                
                # Calculate results
                correct_count = 0
                for i, question in enumerate(st.session_state.questions):
                    user_answer = st.session_state.user_answers.get(i)
                    is_correct = user_answer == question['correct_answer']
                    if is_correct:
                        correct_count += 1
                    
                    st.session_state.quiz_results[i] = {
                        'user_answer': user_answer,
                        'correct_answer': question['correct_answer'],
                        'is_correct': is_correct
                    }
                
                st.session_state.score = correct_count
                st.rerun()
    
    else:
        # Show results
        display_results()

def display_results():
    """Display quiz results with explanations"""
    
    score = st.session_state.score
    total = len(st.session_state.questions)
    percentage = (score / total) * 100
    
    # Score display
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        if percentage >= 80:
            st.balloons()
            st.success(f"🎉 Excellent! You scored {score}/{total} ({percentage:.1f}%)")
        elif percentage >= 60:
            st.info(f"👍 Good job! You scored {score}/{total} ({percentage:.1f}%)")
        else:
            st.warning(f"📚 Keep studying! You scored {score}/{total} ({percentage:.1f}%)")
    
    # Results breakdown
    st.markdown("### 📊 Detailed Results")
    
    for i, question in enumerate(st.session_state.questions):
        result = st.session_state.quiz_results[i]
        
        if result['is_correct']:
            st.markdown('<div class="correct-answer">', unsafe_allow_html=True)
            st.markdown(f"✅ **Question {i+1}:** Correct!")
        else:
            st.markdown('<div class="wrong-answer">', unsafe_allow_html=True)
            st.markdown(f"❌ **Question {i+1}:** Incorrect")
            st.markdown(f"**Your answer:** {result['user_answer']}. {question['options'][result['user_answer']]}")
            st.markdown(f"**Correct answer:** {result['correct_answer']}. {question['options'][result['correct_answer']]}")
        
        st.markdown(f"**Question:** {question['question']}")
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Explanation
        st.markdown('<div class="explanation-box">', unsafe_allow_html=True)
        st.markdown(f"**💡 Explanation:** {question['explanation']}")
        st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown("---")
    
    # Download buttons
    col1, col2, col3 = st.columns(3)
    
    with col1:
        content_with_answers = create_download_content(st.session_state.questions, include_answers=True)
        st.download_button(
            label="📥 Download Quiz with Answers",
            data=content_with_answers,
            file_name=f"quiz_with_answers_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
            mime="text/markdown"
        )
    
    with col2:
        results_summary = f"""# Quiz Results Summary
Score: {score}/{total} ({percentage:.1f}%)
Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Topic: {st.session_state.quiz_config.get('specific_topic', 'General')}

## Question Breakdown:
"""
        for i, question in enumerate(st.session_state.questions):
            result = st.session_state.quiz_results[i]
            status = "✅ Correct" if result['is_correct'] else "❌ Incorrect"
            results_summary += f"\nQ{i+1}: {status}\n"
        
        st.download_button(
            label="📊 Download Results Summary",
            data=results_summary,
            file_name=f"quiz_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
            mime="text/markdown"
        )
    
    with col3:
        if st.button("🔄 Take New Quiz", use_container_width=True):
            st.session_state.current_page = 'upload'
            st.rerun()

if __name__ == "__main__":
    main()