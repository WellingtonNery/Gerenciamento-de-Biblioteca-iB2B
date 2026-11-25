-- Schema da família MySQL (R8). Exige MySQL 8.0.19 ou mais novo
-- (os upserts usam o alias de linha "AS novo").
--
-- Rodar uma vez:
--   cmd:        mysql -u root -p < biblioteca/persistencia/schema.sql
--   PowerShell: Get-Content biblioteca\persistencia\schema.sql | mysql -u root -p
--
-- Se uma versão anterior deste schema já foi criada, apague o banco
-- antes (DROP DATABASE biblioteca;): CREATE TABLE IF NOT EXISTS não
-- acrescenta colunas novas a uma tabela que já existe.

CREATE DATABASE IF NOT EXISTS biblioteca
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE biblioteca;

-- R7: Pessoa é o pré-requisito de Membro e Atendente (mesmo id).
CREATE TABLE IF NOT EXISTS pessoas (
  id   VARCHAR(64)  PRIMARY KEY,
  nome VARCHAR(200) NOT NULL
);

CREATE TABLE IF NOT EXISTS membros (
  id    VARCHAR(64)  PRIMARY KEY,
  nome  VARCHAR(200) NOT NULL,
  email VARCHAR(200) NOT NULL,
  CONSTRAINT fk_membros_pessoa FOREIGN KEY (id) REFERENCES pessoas (id)
);

CREATE TABLE IF NOT EXISTS atendentes (
  id        VARCHAR(64)  PRIMARY KEY,
  nome      VARCHAR(200) NOT NULL,
  matricula VARCHAR(64)  NOT NULL,
  CONSTRAINT fk_atendentes_pessoa FOREIGN KEY (id) REFERENCES pessoas (id)
);

-- R1: situacao guarda o nome do estado; reservante_id é a reserva
-- ativa e tomador_id é quem está com o livro (R4).
CREATE TABLE IF NOT EXISTS livros (
  id             VARCHAR(64)  PRIMARY KEY,
  titulo         VARCHAR(200) NOT NULL,
  autor          VARCHAR(200) NOT NULL,
  situacao       VARCHAR(20)  NOT NULL DEFAULT 'LIVRE',
  vencimento     DATE         NULL,
  num_renovacoes INT          NOT NULL DEFAULT 0,
  reservante_id  VARCHAR(64)  NULL,
  tomador_id     VARCHAR(64)  NULL,
  CONSTRAINT fk_livros_reservante FOREIGN KEY (reservante_id) REFERENCES membros (id),
  CONSTRAINT fk_livros_tomador    FOREIGN KEY (tomador_id)    REFERENCES membros (id)
);

CREATE TABLE IF NOT EXISTS emprestimos (
  id             VARCHAR(64) PRIMARY KEY,
  id_livro       VARCHAR(64) NOT NULL,
  id_membro      VARCHAR(64) NOT NULL,
  data_retirada  DATE        NOT NULL,
  data_prevista  DATE        NOT NULL,
  num_renovacoes INT         NOT NULL DEFAULT 0,
  CONSTRAINT fk_emprestimos_livro  FOREIGN KEY (id_livro)  REFERENCES livros (id),
  CONSTRAINT fk_emprestimos_membro FOREIGN KEY (id_membro) REFERENCES membros (id)
);

-- R6: a idempotência vira chave primária; INSERT duplicado falha
-- atomicamente e o executor devolve o resultado gravado.
CREATE TABLE IF NOT EXISTS solicitacoes (
  id        VARCHAR(64) PRIMARY KEY,
  resultado JSON        NULL,
  criada_em TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP
);
