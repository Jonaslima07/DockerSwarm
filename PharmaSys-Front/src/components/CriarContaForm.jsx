import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { FaEye, FaEyeSlash } from 'react-icons/fa';
import { auth, provider, signInWithPopup } from '../firebase';
import './logincss.css';

const CriarContaForm = () => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [birthDate, setBirthDate] = useState('');
  const [phone, setPhone] = useState('');
  const [crf, setCrf] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [toastMessage, setToastMessage] = useState('');
  const [toastType, setToastType] = useState('success');
  const [fieldErrors, setFieldErrors] = useState({});

  const navigate = useNavigate();

  const showToast = (message, type) => {
    setToastMessage(message);
    setToastType(type);
    setTimeout(() => setToastMessage(''), 3000);
  };

  const togglePasswordVisibility = () => setShowPassword(!showPassword);
  const toggleConfirmPasswordVisibility = () => setShowConfirmPassword(!showConfirmPassword);

  // Função para calcular idade exata
  const calcularIdade = (dataNascimento) => {
    const hoje = new Date();
    const nascimento = new Date(dataNascimento);
    
    let idade = hoje.getFullYear() - nascimento.getFullYear();
    const mes = hoje.getMonth() - nascimento.getMonth();
    
    if (mes < 0 || (mes === 0 && hoje.getDate() < nascimento.getDate())) {
      idade--;
    }
    
    return idade;
  };

  const checkUserExists = async (field, value) => {
    try {
      const response = await fetch(`http://localhost:5000/usuarios/usuarios/verificar-cadastro?${field}=${encodeURIComponent(value)}`);
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.mensagem || 'Erro ao verificar usuário');
      }
      const data = await response.json();
      return data;
    } catch (error) {
      console.error(`Erro ao verificar ${field}:`, error);
      return { existe: false, campos: {} };
    }
  };

  // Verificar dados em tempo real
  const verificarDadosUnicos = async (campo, valor) => {
    if (!valor) return;

    const resultado = await checkUserExists(campo, valor);
    
    if (resultado.existe) {
      setFieldErrors(prev => ({
        ...prev,
        [campo]: `Este ${campo === 'email' ? 'e-mail' : campo === 'phone' ? 'telefone' : 'CRF'} já está cadastrado`
      }));
      return true;
    } else {
      setFieldErrors(prev => {
        const newErrors = { ...prev };
        delete newErrors[campo];
        return newErrors;
      });
      return false;
    }
  };

  // Verificar todos os dados antes do submit
  const verificarTodosDados = async (email, phone, crf) => {
    const erros = {};
    let temErro = false;

    // Verificar email
    const resultadoEmail = await checkUserExists('email', email);
    if (resultadoEmail.existe && resultadoEmail.campos?.email) {
      erros.email = 'Este e-mail já está cadastrado';
      temErro = true;
    }

    // Verificar telefone
    const resultadoPhone = await checkUserExists('phone', phone);
    if (resultadoPhone.existe && resultadoPhone.campos?.phone) {
      erros.phone = 'Este telefone já está cadastrado';
      temErro = true;
    }

    // Verificar CRF se preenchido
    if (crf) {
      const resultadoCrf = await checkUserExists('crf', crf);
      if (resultadoCrf.existe && resultadoCrf.campos?.crf) {
        erros.crf = 'Este CRF já está cadastrado';
        temErro = true;
      }
    }

    setFieldErrors(erros);
    return temErro;
  };

  const createUser = async (dados) => {
    try {
      const response = await fetch("http://localhost:5000/usuarios", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(dados),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.mensagem || "Erro ao criar usuário");
      }

      return await response.json();
    } catch (error) {
      console.error("Erro detalhado:", error);
      throw error;
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    // Limpar erros anteriores
    setFieldErrors({});

    // Validações básicas
    const trimmedName = name.trim();
    const trimmedEmail = email.trim();
    const trimmedPhone = phone.trim();
    const trimmedCrf = crf.trim();

    if (!trimmedName || !trimmedEmail || !birthDate || !trimmedPhone || !password || !confirmPassword) {
      showToast('Preencha todos os campos obrigatórios.', 'error');
      return;
    }

    // VALIDAÇÃO DE DATA FUTURA E IDADE MÍNIMA
    const today = new Date();
    const selectedDate = new Date(birthDate);
    
    if (selectedDate > today) {
      showToast('A data de nascimento não pode ser futura.', 'error');
      return;
    }

    const idade = calcularIdade(birthDate);
    if (idade < 18) {
      showToast('É necessário ter pelo menos 18 anos para se cadastrar.', 'error');
      return;
    }

    if (!/^[A-Za-zÀ-ÿ\s]+$/.test(trimmedName)) {
      showToast('O nome só pode conter letras e espaços.', 'error');
      return;
    }

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      showToast('E-mail inválido.', 'error');
      return;
    }

    if (!/^\d{10,15}$/.test(trimmedPhone)) {
      showToast('Telefone inválido. Use apenas números com DDD.', 'error');
      return;
    }

    if (trimmedCrf && !/^\d+$/.test(trimmedCrf)) {
      showToast('O CRF deve conter apenas números.', 'error');
      return;
    }

    if (password.length < 6) {
      showToast('A senha deve ter pelo menos 6 caracteres.', 'error');
      return;
    }

    if (password !== confirmPassword) {
      showToast('As senhas não coincidem.', 'error');
      return;
    }

    setIsLoading(true);

    try {
      // Verificar se dados já existem no banco
      const dadosExistem = await verificarTodosDados(trimmedEmail, trimmedPhone, trimmedCrf);
      
      if (dadosExistem) {
        showToast('Corrija os campos destacados em vermelho.', 'error');
        return;
      }

      // Formatar data para YYYY-MM-DD
      const formattedDate = new Date(birthDate).toISOString().split('T')[0];

      // Criar objeto de usuário
      const newUser = {
        name: trimmedName,
        email: trimmedEmail,
        phone: trimmedPhone,
        password: password,
        birthDate: formattedDate,
        crf: trimmedCrf || null,
        role: trimmedCrf ? 'farmacêutico' : 'administrador',
        emailConfirmed: true
      };

      // Criar usuário no backend
      const userData = await createUser(newUser);
      
      // Login automático após cadastro
      const loginResponse = await fetch('http://localhost:5000/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: trimmedEmail, password }),
      });

      const loginData = await loginResponse.json();
      if (!loginResponse.ok) throw new Error(loginData.mensagem || 'Erro no login automático');

      // Salvar dados do usuário
      localStorage.setItem('userData', JSON.stringify({
        token: loginData.token,
        user: loginData.user
      }));

      showToast('Conta criada com sucesso!', 'success');

      // Redirecionar
      setTimeout(() => {
        navigate(loginData.user.cadastro_completo ? '/cadastrarlotes' : '/completarcadastro');
      }, 1500);

    } catch (error) {
      console.error('Erro detalhado:', error);
      showToast(error.message || 'Erro ao processar o cadastro', 'error');
    } finally {
      setIsLoading(false);
    }
  };

  const handleGoogleSignup = async () => {
    setIsLoading(true);
    try {
      const result = await signInWithPopup(auth, provider);
      const user = result.user;
      const idToken = await user.getIdToken(true);

      const res = await fetch('http://localhost:5000/auth/firebase', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ idToken }),
      });

      const data = await res.json();

      if (!res.ok) throw new Error(data.mensagem || 'Erro com Firebase');

      localStorage.setItem('userData', JSON.stringify({ token: data.token, user: data.user }));

      showToast('Conta criada com Google!', 'success');

      setTimeout(() => {
        if (!data.user.cadastroCompleto) {
          navigate('/completarcadastro');
        } else {
          navigate('/cadastrarlotes');
        }
      }, 1500);
    } catch (error) {
      console.error('Erro com Firebase:', error);
      showToast(error.message, 'error');
    } finally {
      setIsLoading(false);
    }
  };

  // Calcular data máxima (18 anos atrás)
  const calcularDataMaxima = () => {
    const hoje = new Date();
    const dataMaxima = new Date();
    dataMaxima.setFullYear(hoje.getFullYear() - 18);
    return dataMaxima.toISOString().split('T')[0];
  };

  // Handlers para verificação em tempo real
  const handleEmailChange = async (e) => {
    setEmail(e.target.value);
    if (e.target.value && e.target.value.includes('@')) {
      await verificarDadosUnicos('email', e.target.value);
    }
  };

  const handlePhoneChange = async (e) => {
    setPhone(e.target.value);
    if (e.target.value.length >= 10) {
      await verificarDadosUnicos('phone', e.target.value);
    }
  };

  const handleCrfChange = async (e) => {
    setCrf(e.target.value);
    if (e.target.value) {
      await verificarDadosUnicos('crf', e.target.value);
    }
  };

  return (
    <div style={styles.authContainer}>
      <div style={styles.authLeft}>
        <img src="images/pill.png" alt="Logo" style={styles.logo} />
        <h1 style={styles.h1}>PharmaSys</h1>
        <p style={styles.p}>Sistema de Gestão Farmacêutica</p>
      </div>

      <div style={styles.authRight}>
        <div style={styles.authContent}>
          <h2 style={styles.h2}>Crie sua Conta</h2>
          <p style={styles.subtitle}>Preencha os dados abaixo para se registrar</p>

          {toastMessage && (
            <div style={{
              ...styles.toast,
              backgroundColor: toastType === 'success' ? '#d4edda' : '#f8d7da',
              color: toastType === 'success' ? '#155724' : '#721c24'
            }}>
              {toastMessage}
            </div>
          )}

          <form onSubmit={handleSubmit} style={styles.form}>
            <div style={styles.formGroup}>
              <label style={styles.label1}>Nome completo</label>
              <input 
                type="text" 
                value={name} 
                onChange={(e) => setName(e.target.value)} 
                style={{
                  ...styles.input1,
                  borderColor: fieldErrors.name ? 'red' : '#ddd'
                }} 
                disabled={isLoading} 
              />
              {fieldErrors.name && <span style={styles.errorText}>{fieldErrors.name}</span>}
            </div>

            <div style={styles.formGroup}>
              <label style={styles.label2}>Email</label>
              <input 
                type="email" 
                value={email} 
                onChange={handleEmailChange} 
                style={{
                  ...styles.input2,
                  borderColor: fieldErrors.email ? 'red' : '#ddd'
                }} 
                disabled={isLoading} 
              />
              {fieldErrors.email && <span style={styles.errorText}>{fieldErrors.email}</span>}
            </div>

            <div style={styles.formGroup}>
              <label style={styles.labelBirthDate}>Data de Nascimento</label>
              <input 
                type="date" 
                value={birthDate} 
                onChange={(e) => setBirthDate(e.target.value)} 
                max={calcularDataMaxima()}
                style={styles.inputBirthDate} 
                disabled={isLoading} 
              />
            </div>

            <div style={styles.formGroup}>
              <label style={styles.label3}>Telefone</label>
              <input 
                type="tel" 
                value={phone} 
                onChange={handlePhoneChange} 
                style={{
                  ...styles.input3,
                  borderColor: fieldErrors.phone ? 'red' : '#ddd'
                }} 
                disabled={isLoading} 
              />
              {fieldErrors.phone && <span style={styles.errorText}>{fieldErrors.phone}</span>}
            </div>

            <div style={styles.formGroup}>
              <label style={styles.labelRegistration}>CRF (Opcional)</label>
              <input 
                type="text" 
                value={crf} 
                onChange={handleCrfChange} 
                style={{
                  ...styles.inputRegistration,
                  borderColor: fieldErrors.crf ? 'red' : '#ddd'
                }} 
                disabled={isLoading} 
              />
              {fieldErrors.crf && <span style={styles.errorText}>{fieldErrors.crf}</span>}
            </div>

            <div style={styles.formGroup}>
              <label style={styles.label4}>Senha</label>
              <div style={styles.passwordContainer}>
                <input 
                  type={showPassword ? 'text' : 'password'} 
                  value={password} 
                  onChange={(e) => setPassword(e.target.value)} 
                  style={styles.input4} 
                  disabled={isLoading} 
                />
                <span style={styles.eyeIcon} onClick={togglePasswordVisibility}>
                  {showPassword ? <FaEyeSlash /> : <FaEye />}
                </span>
              </div>
            </div>

            <div style={styles.formGroup}>
              <label style={styles.label5}>Confirmar Senha</label>
              <div style={styles.passwordContainer}>
                <input 
                  type={showConfirmPassword ? 'text' : 'password'} 
                  value={confirmPassword} 
                  onChange={(e) => setConfirmPassword(e.target.value)} 
                  style={styles.input5} 
                  disabled={isLoading} 
                />
                <span style={styles.eyeIcontwo} onClick={toggleConfirmPasswordVisibility}>
                  {showConfirmPassword ? <FaEyeSlash /> : <FaEye />}
                </span>
              </div>
            </div>

            <button type="submit" style={styles.button} disabled={isLoading}>
              {isLoading ? 'Criando...' : 'Criar Conta'}
            </button>
          </form>

          <div style={styles.googleWrapper}>
            <button onClick={handleGoogleSignup} style={styles.googleButton} disabled={isLoading}>
              Criar conta com Google
            </button>
          </div>

          <p style={styles.registerLink}>
            Já tem uma conta? <Link to="/login" style={styles.link}>Faça login</Link>
          </p>
        </div>
      </div>
    </div>
  );
};

// Manter os mesmos estilos do original e adicionar estilo para erro
const styles = {
  // ... (manter todos os estilos anteriores)
  
  errorText: {
    color: 'red',
    fontSize: '12px',
    marginTop: '5px',
    display: 'block'
  },

  googleWrapper: {
    position: 'relative',
    width: '422px',
    left: '-100px',
    top: '-180px',
    marginTop: '10px',
    display: 'flex',
    justifyContent: 'center',
    backgroundColor: 'transparent',
    zIndex: 1, 
  },
  googleInnerWrapper: {
    transform: 'scale(0.9)',
    width: '100%',
    display: 'flex',
    justifyContent: 'center'
  },
  passwordContainer: {
    position: 'relative',
    width: '200px', 
  },
  eyeIcontwo: {
    position: 'absolute',
    right: '10px',
    top: '50%',
    transform: 'translateY(-50%)',
    cursor: 'pointer',
    color: '#666',
    fontSize: '16px',
    zIndex: 2,
    marginTop: '-150px',
    left: '390px'
  },
  eyeIcon: {
    position: 'absolute',
    right: '10px',
    top: '40px',
    transform: 'translateY(-50%)',
    cursor: 'pointer',
    color: '#666',
    fontSize: '16px',
    zIndex: 2,
    marginTop: '-25px'
  },
  authContainer: {
    display: 'flex',
    height: '100vh',
    backgroundColor: 'white',
    width: '1500px',
    overflow: 'hidden',
  },
  authLeft: {
    flex: 1,
    backgroundColor: '#001f3d',
    color: 'white',
    display: 'flex',
    flexDirection: 'column',
    justifyContent: 'center',
    alignItems: 'center',
    padding: '2rem',
    position: 'relative',
    left:'-113px'
  },
  logo: {
    width: '25px',
    position:'relative',
    marginBottom: '10px',
    left: '98px',
    top:'43px'
  },
  h1: {
    fontSize: '32px',
    marginBottom: '10px',
    fontWeight: 'bold',
  },
  p: {
    fontSize: '16px',
    color: '#78C2FF',
  },
  authRight: {
    flex: 1,
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
    padding: '2rem',
  },
  authContent: {
    width: '100%',
    maxWidth: '400px',
  },
  h2: {
    fontSize: '24px',
    marginBottom: '10px',
    fontWeight: 'bold',
    color: '#001f3d',
    position: 'relative',
    top:'245px',
    left:'45px',
  },
  subtitle: {
    fontSize: '16px',
    color: '#666',
    marginBottom: '2rem',
    position: 'relative',
    top:'245px',
    left:'-30px',
  },
  form: {
    width: '100%',
    display: 'flex',
    flexDirection: 'column',
    gap: '20px',
    position: 'relative',
    left:'-100px',
  },
  formGroup: {
    marginBottom: '1.5rem',
  },
  inputBirthDate: {
    width: '418px',
    padding: '10px',
    borderRadius: '6px',
    border: '1px solid #ddd',
    fontSize: '14px',
    boxSizing: 'border-box',
    position: 'relative',
    top:'175px',
  },
  labelBirthDate: {
    display: 'block',
    fontSize: '14px',
    color: 'black',
    marginBottom: '0.5rem',
    fontWeight: '500',
    position: 'relative',
    top:'175px',
  },
  label1: {
    display: 'block',
    fontSize: '14px',
    color: '#333',
    marginBottom: '0.5rem',
    fontWeight: '500',
    position: 'relative',
    top:'239px',
  },
  label2: {
    display: 'block',
    fontSize: '14px',
    color: '#333',
    marginBottom: '0.5rem',
    fontWeight: '500',
    position: 'relative',
    top:'209px',
  },
  label3: {
    display: 'block',
    fontSize: '14px',
    color: '#333',
    marginBottom: '0.5rem',
    fontWeight: '500',
    position: 'relative',
    top:'148px',
    left:'220px'
  },
  label4: {
    display: 'block',
    fontSize: '14px',
    color: '#333',
    marginBottom: '0.5rem',
    fontWeight: '500',
    position: 'relative',
    top:'-1px',
  },
  label5: {
    display: 'block',
    fontSize: '14px',
    color: '#333',
    marginBottom: '0.5rem',
    fontWeight: '500',
    position: 'relative',
    top:'-145px',
    left:'218px',
  },
  input1: {
    width: '418px',
    padding: '10px',
    borderRadius: '6px',
    border: '1px solid #ddd',
    fontSize: '14px',
    boxSizing: 'border-box',
    position: 'relative',
    top:'238px',
  },
  input2: {
    width: '418px',
    padding: '10px',
    borderRadius: '6px',
    border: '1px solid #ddd',
    fontSize: '14px',
    boxSizing: 'border-box',
    position: 'relative',
    top:'210px',
  },
  inputRegistration: {
    width: '200px',
    padding: '10px',
    borderRadius: '6px',
    border: '1px solid #ddd',
    fontSize: '14px',
    boxSizing: 'border-box',
    position: 'relative',
    top: '30px',
  },
  labelRegistration: {
    display: 'block',
    fontSize: '14px',
    color: '#333',
    marginBottom: '0.5rem',
    fontWeight: '500',
    position: 'relative',
    top: '32px',
  },
  input3: {
    width: '200px',
    padding: '10px',
    borderRadius: '6px',
    border: '1px solid #ddd',
    fontSize: '14px',
    boxSizing: 'border-box',
    position: 'relative',
    top: '145px',
    left:'220px'
  },
  input4: {
    width: '200px',
    padding: '10px',
    borderRadius: '6px',
    border: '1px solid #ddd',
    fontSize: '14px',
    boxSizing: 'border-box',
    position: 'relative',
    top: '-35px',
    marginTop: '30px',
    paddingRight: '40px', 
  },
  input5: {
    width: '200px',
    padding: '10px',
    borderRadius: '6px',
    border: '1px solid #ddd',
    fontSize: '14px',
    boxSizing: 'border-box',
    position: 'relative',
    top: '-150px',
    left: '218px',
    paddingRight: '40px', 
  },
  button: {
    width: '422px',
    backgroundColor: '#001f3d',
    color: 'white',
    padding: '8px',
    border: 'none',
    borderRadius: '6px',
    cursor: 'pointer',
    fontSize: '16px',
    fontWeight: '500',
    marginTop: '1rem',
    position: 'relative',
    top:'-190px',
  },
  registerLink: {
    textAlign: 'center',
    fontSize: '14px',
    marginTop: '1.5rem',
    color: '#78C2FF',
    position: 'relative',
    top:'-190px',
    left:'-100px'
  },
  link: {
    textDecoration: 'none',
    fontWeight: '500',
    color: '#78C2FF',
  },
  toast: {
    padding: '12px',
    borderRadius: '6px',
    marginBottom: '-6rem',
    fontSize: '14px',
    position: 'relative',
    left:'240px',
    top:'50px',
    boxShadow: '0 2px 10px rgba(0, 0, 0, 0.1)',
  },
};

export default CriarContaForm;