import React, { useEffect, useState } from 'react';
import { Outlet, useNavigate } from 'react-router-dom';
import Header from '../components/Header';
import HeaderLoggedIn from '../components/HeaderLoggedIn';
import Footer from '../components/Footer';

const Layout = () => {
  const [showLoggedInHeader, setShowLoggedInHeader] = useState(false);
  const navigate = useNavigate();

  // Verifica se o usuário está logado baseado no token
  const checkLoginStatus = () => {
    const userDataString = localStorage.getItem('userData');
    if (!userDataString) {
      setShowLoggedInHeader(false);
      return;
    }

    const userData = JSON.parse(userDataString);
    setShowLoggedInHeader(!!userData?.token); // baseia no token
  };

  useEffect(() => {
    checkLoginStatus();

    // Atualiza estado caso o localStorage mude em outra aba
    const handleStorageChange = () => checkLoginStatus();
    window.addEventListener('storage', handleStorageChange);

    return () => {
      window.removeEventListener('storage', handleStorageChange);
    };
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('userData');
    setShowLoggedInHeader(false);
    navigate('/');
  };

  return (
    <>
      {showLoggedInHeader ? (
        <HeaderLoggedIn onLogout={handleLogout} />
      ) : (
        <Header />
      )}
      <main>
        <Outlet />
      </main>
      <Footer />
    </>
  );
};

export default Layout;
