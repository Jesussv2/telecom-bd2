-- Conectar como administrador y establecer CURRENT_SCHEMA en la copia restaurada.
-- Ejemplo: ALTER SESSION SET CURRENT_SCHEMA=BD2_R_IDENTIFICADOR;
-- Rechaza el esquema de producción. Todos los datos de prueba se revierten.
SET SERVEROUTPUT ON
DECLARE
  v_schema VARCHAR2(128) := SYS_CONTEXT('USERENV','CURRENT_SCHEMA');
  v_id NUMBER;
  v_count NUMBER;
  v_name VARCHAR2(150);
BEGIN
  IF NOT REGEXP_LIKE(v_schema,'^BD2_R_[A-F0-9]{12}$') THEN
    RAISE_APPLICATION_ERROR(-20001,'Use exclusivamente un esquema restaurado BD2_R_IDENTIFICADOR');
  END IF;
  SAVEPOINT demo_crud;
  INSERT INTO CLIENTE(tipo_documento,numero_documento,nombre,estado)
  VALUES ('DNI',TO_CHAR(TRUNC(DBMS_RANDOM.VALUE(80000000,89999999))),'Demostracion temporal','ACTIVO')
  RETURNING id_cliente INTO v_id;
  SELECT COUNT(*) INTO v_count FROM CLIENTE WHERE id_cliente=v_id;
  IF v_count<>1 THEN RAISE_APPLICATION_ERROR(-20002,'Fallo de creacion o consulta'); END IF;
  UPDATE CLIENTE SET nombre='Demostracion editada' WHERE id_cliente=v_id;
  SELECT nombre INTO v_name FROM CLIENTE WHERE id_cliente=v_id;
  IF v_name<>'Demostracion editada' THEN RAISE_APPLICATION_ERROR(-20003,'Fallo de edicion'); END IF;
  DELETE FROM CLIENTE WHERE id_cliente=v_id;
  SELECT COUNT(*) INTO v_count FROM CLIENTE WHERE id_cliente=v_id;
  IF v_count<>0 THEN RAISE_APPLICATION_ERROR(-20004,'Fallo de eliminacion'); END IF;
  ROLLBACK TO demo_crud;
  DBMS_OUTPUT.PUT_LINE('CRUD ORACLE OK EN '||v_schema||' SIN FILAS TEMPORALES');
EXCEPTION WHEN OTHERS THEN
  ROLLBACK;
  RAISE;
END;
/
