import React, { useState, useEffect } from "react";
import { Button, Form, Modal } from "react-bootstrap";
import { useNavigate, useParams } from "react-router-dom";
import { toast, ToastContainer } from "react-toastify";
import "react-toastify/dist/ReactToastify.css";

const MedicamentosForm = ({ batch, onClose, onSave }) => {
  const [formData, setFormData] = useState({
    id: null,
    number: "",
    lotNumber: "",
    expirationDate: "",
    manufacturer: "",
    quantity: 1,
    medicationName: "",
    medicationImage: "",
    manufacturingDate: "",
    grams: 0,
  });

  const [formErrors, setFormErrors] = useState({
    number: false,
    duplicateNumber: false,
  });

  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [existemLotes, setExistemLotes] = useState(false);
  const navigate = useNavigate();
  const { id } = useParams();

  const getToken = () => {
    const userDataString = localStorage.getItem("userData");
    if (!userDataString) return null;
    const userData = JSON.parse(userDataString);
    return userData?.token || null;
  };

  // Verificar se existem lotes cadastrados
  useEffect(() => {
    const verificarLotes = async () => {
      const token = getToken();
      if (!token) {
        navigate("/login");
        return;
      }

      try {
        const response = await fetch("http://localhost:5000/lotes/existem", {
          method: "GET",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setExistemLotes(data.existemLotes);
        }
      } catch (error) {
        console.error("Erro ao verificar lotes:", error);
      }
    };

    verificarLotes();
  }, [navigate]);

  // Função para buscar dados do lote
  const fetchLoteData = async (numeroLote) => {
    const token = getToken();
    if (!token) return;

    try {
      const response = await fetch(`http://localhost:5000/lotes?numeroLote=${numeroLote}`, {
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(errorText || "Erro ao buscar dados do lote");
      }

      const data = await response.json();
      if (data && data.length > 0) {
        const lote = data[0];
        
        setFormData(prev => ({
          ...prev,
          lotNumber: lote.loteCompraMedicamento || "",
          medicationName: lote.nomeMedicamento || "",
          manufacturer: lote.fornecedor || "",
          grams: lote.gramas || 0,
          quantity: lote.quantidadeRecebida || 1,
          manufacturingDate: lote.dataFabricacao ? 
            new Date(lote.dataFabricacao).toISOString().split('T')[0] : "",
          expirationDate: lote.dataValidade ? 
            new Date(lote.dataValidade).toISOString().split('T')[0] : ""
        }));
      } else {
        // Limpa os campos se não encontrar o lote
        setFormData(prev => ({
          ...prev,
          lotNumber: "",
          medicationName: "",
          manufacturer: "",
          grams: 0,
          quantity: 1,
          manufacturingDate: "",
          expirationDate: ""
        }));
        
        toast.warning("Nenhum lote encontrado com este código. Cadastre o lote primeiro.");
      }
    } catch (error) {
      console.error("Erro ao buscar dados do lote:", error);
      toast.error("Erro ao buscar dados do lote");
    }
  };

  useEffect(() => {
    if (batch) {
      const formatDate = (dateString) => {
        if (!dateString) return "";
        try {
          const date = new Date(dateString);
          return date.toISOString().split("T")[0];
        } catch (e) {
          console.error("Erro ao formatar data:", e);
          return "";
        }
      };

      setFormData({
        ...batch,
        expirationDate: formatDate(batch.expirationDate),
        manufacturingDate: formatDate(batch.manufacturingDate),
      });
    } else {
      const today = new Date().toISOString().split("T")[0];
      setFormData({
        id: null,
        number: "",
        lotNumber: "",
        expirationDate: today,
        manufacturer: "",
        quantity: 0,
        medicationName: "",
        medicationImage: "",
        manufacturingDate: today,
        grams: 0,
      });
    }
  }, [batch]);

  const checkDuplicates = async (number) => {
    const token = getToken();
    if (!token) return false;

    try {
      const response = await fetch(`http://localhost:5000/medicamentos?number=${number}`, {
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
      });

      if (response.ok) {
        const medicamentos = await response.json();
        // Verifica se existe algum medicamento com o mesmo número (exceto o atual se estiver editando)
        return medicamentos.some(med => 
          med.number.toLowerCase() === number.toLowerCase() && 
          (!batch || med.id !== batch.id)
        );
      }
      return false;
    } catch (error) {
      console.error("Erro ao verificar duplicatas:", error);
      return false;
    }
  };

  const saveBatch = async (batchData) => {
    setIsLoading(true);
    setErrorMessage("");

    try {
      // Verificação adicional: existe lote correspondente?
      const token = getToken();
      const loteResponse = await fetch(`http://localhost:5000/lotes?numeroLote=${batchData.number}`, {
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
      });

      if (!loteResponse.ok || !(await loteResponse.json()).length) {
        throw new Error("Não existe lote correspondente. Cadastre o lote primeiro.");
      }

      const isEdit = !!batchData.id;
      const endpoint = isEdit
        ? `http://localhost:5000/medicamentos/${batchData.id}`
        : "http://localhost:5000/medicamentos";

      const payload = {
        number: batchData.number,
        lotNumber: batchData.lotNumber,
        expirationDate: batchData.expirationDate,
        manufacturer: batchData.manufacturer,
        quantity: Number(batchData.quantity) || 1,
        medicationName: batchData.medicationName,
        medicationImage: batchData.medicationImage || null,
        manufacturingDate: batchData.manufacturingDate,
        grams: parseFloat(batchData.grams) || 0,
      };

      const response = await fetch(endpoint, {
        method: isEdit ? "PUT" : "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.message || "Erro ao salvar o medicamento");
      }

      const result = await response.json();
      toast.success(
        isEdit ? "Medicamento atualizado com sucesso!" : "Medicamento adicionado com sucesso!"
      );
      return result;
    } catch (error) {
      setErrorMessage(error.message || "Erro ao salvar o medicamento");
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  const handleInputChange = async (name, value) => {
    if (name === "number") {
      const normalizedValue = value.replace(/\s+/g, '').toUpperCase();
      setFormData(prev => ({ ...prev, [name]: normalizedValue }));
      
      // Verifica duplicatas
      const isDuplicate = await checkDuplicates(normalizedValue);
      
      setFormErrors({
        number: !normalizedValue.trim(),
        duplicateNumber: isDuplicate
      });

      // Busca dados do lote se não for duplicado e tiver pelo menos 3 caracteres
      if (!isDuplicate && normalizedValue.length >= 3) {
        fetchLoteData(normalizedValue);
      }
    } else if (name === "medicationImage") {
      setFormData(prev => ({ ...prev, [name]: value }));
    } else {
      setFormData(prev => ({ ...prev, [name]: value }));
    }
  };

  const handleImageChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onloadend = () => {
        handleInputChange("medicationImage", reader.result);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleSubmit = async () => {
    // Validação: existem lotes cadastrados no sistema?
    if (!existemLotes) {
      toast.warning("Nenhum lote cadastrado no sistema! Cadastre um lote antes de adicionar o medicamento.");
      return;
    }

    if (!formData.number.trim()) {
      setErrorMessage("O código do lote de farmácia é obrigatório");
      return;
    }

    if (formErrors.duplicateNumber) {
      setErrorMessage("Este código de lote de farmácia já existe");
      return;
    }

    if (!formData.lotNumber.trim()) {
      setErrorMessage("Nenhum lote encontrado com este código. Cadastre o lote primeiro.");
      return;
    }

    try {
      await saveBatch(formData);
      onSave();
    } catch (error) {
      console.error("Erro ao salvar medicamento:", error);
      toast.error(error.message);
    }
  };

  return (
    <Modal show={true} onHide={onClose}>
      <Modal.Header
        style={{
          backgroundColor: "#CCCCCC",
          padding: "20px",
          borderRadius: "8px",
        }}
        closeButton
      >
        <Modal.Title style={{ backgroundColor: "#CCCCCC" }}>
          {formData.id ? "Editar Medicamento" : "Adicionar Medicamento"}
        </Modal.Title>
      </Modal.Header>
      <Modal.Body style={{ backgroundColor: "#CCCCCC" }}>
        {errorMessage && (
          <div className="alert alert-danger" role="alert">
            {errorMessage}
          </div>
        )}

        {!existemLotes && (
          <div className="alert alert-warning" role="alert">
            <strong>Atenção!</strong> Nenhum lote cadastrado no sistema. É necessário cadastrar um lote antes de adicionar medicamentos.
          </div>
        )}

        <Form
          style={{
            backgroundColor: "#CCCCCC",
            padding: "20px",
            borderRadius: "8px",
          }}
        >
          <Form.Group className="mb-3" controlId="number">
            <Form.Label style={{ color: "#000000" }}>
              Código Lote de Farmácia *
            </Form.Label>
            <Form.Control
              type="text"
              placeholder="Digite o código do lote de farmácia"
              value={formData.number}
              onChange={(e) => {
                if (e.target.value.length <= 12) {
                  handleInputChange("number", e.target.value);
                }
              }}
              isInvalid={formErrors.number || formErrors.duplicateNumber}
              disabled={!existemLotes}
            />
            <Form.Control.Feedback
              type="invalid"
              style={{ marginTop: "-16px", fontSize: "14px", color: "#dc3545" }}
            >
              {formErrors.duplicateNumber
                ? "Este código de lote de farmácia já existe"
                : "Informe um código válido"}
            </Form.Control.Feedback>
            <Form.Text className="text-muted">
              Digite o código do lote para carregar automaticamente os dados
            </Form.Text>
          </Form.Group>

          <Form.Group className="mb-3" controlId="medicationName">
            <Form.Label style={{ color: "#000000" }}>
              Nome do Medicamento
            </Form.Label>
            <Form.Control
              type="text"
              value={formData.medicationName}
              readOnly
            />
          </Form.Group>

          <Form.Group className="mb-3" controlId="lotNumber">
            <Form.Label style={{ color: "#000000" }}>
              Lote de Compra do Medicamento
            </Form.Label>
            <Form.Control
              type="text"
              value={formData.lotNumber}
              readOnly
            />
          </Form.Group>

          <Form.Group className="mb-3" controlId="manufacturer">
            <Form.Label style={{ color: "#000000" }}>Fabricante</Form.Label>
            <Form.Control
              type="text"
              value={formData.manufacturer}
              readOnly
            />
          </Form.Group>

          <Form.Group className="mb-3" controlId="quantity">
            <Form.Label style={{ color: "#000000" }}>Quantidade</Form.Label>
            <Form.Control
              type="number"
              value={formData.quantity}
              readOnly
            />
          </Form.Group>

          <Form.Group className="mb-3" controlId="grams">
            <Form.Label style={{ color: "#000000" }}>
              Gramas do Medicamento
            </Form.Label>
            <Form.Control
              type="number"
              step="0.01"
              value={formData.grams}
              readOnly
            />
          </Form.Group>

          <Form.Group className="mb-3" controlId="manufacturingDate">
            <Form.Label style={{ color: "#000000" }}>
              Data de Fabricação
            </Form.Label>
            <Form.Control
              type="date"
              value={formData.manufacturingDate}
              readOnly
            />
          </Form.Group>

          <Form.Group className="mb-3" controlId="expirationDate">
            <Form.Label style={{ color: "#000000" }}>
              Data de Validade
            </Form.Label>
            <Form.Control
              type="date"
              value={formData.expirationDate}
              readOnly
            />
          </Form.Group>

          <Form.Group className="mb-3" controlId="medicationImage">
            <Form.Label style={{ color: "#000000" }}>
              Imagem do Medicamento
            </Form.Label>
            <Form.Control
              type="file"
              accept="image/*"
              onChange={handleImageChange}
              disabled={!existemLotes}
            />
          </Form.Group>
        </Form>
      </Modal.Body>
      <Modal.Footer style={{ backgroundColor: "#CCCCCC" }}>
        <Button variant="secondary" onClick={onClose} disabled={isLoading}>
          Cancelar
        </Button>
        <Button 
          variant="primary" 
          onClick={handleSubmit} 
          disabled={isLoading || !existemLotes || !formData.number.trim()}
        >
          {isLoading ? "Salvando..." : formData.id ? "Atualizar" : "Salvar"}
        </Button>
      </Modal.Footer>

      <ToastContainer
        position="top-right"
        autoClose={5000}
        hideProgressBar={false}
      />
    </Modal>
  );
};

export default MedicamentosForm;