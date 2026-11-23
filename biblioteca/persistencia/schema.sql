-- Schema da família MySQL (R8). Rodar uma vez:
--   mysql -u root -p < biblioteca/persistencia/schema.sql

CREATE DATABASE IF NOT EXISTS biblioteca
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE biblioteca;

CREATE TABLE IF NOT EXISTS membros (
  id    VARCHAR(64)  PRIMARY KEY,
  nome  VARCHAR(200) NOT NULL,
  email VARCHAR(200) NOT NULL
);

CREATE TABLE IF NOT EXISTS livros (
  id             VARCHAR(64)  PRIMARY KEY,
  titulo         VARCHAR(200) NOT NULL,
  autor          VARCHAR(200) NOT NULL,
  situacao       VARCHAR(20)  NOT NULL DEFAULT 'LIVRE',
  vencimento     DATE         NULL,
  num_renovacoes INT          NOT NULL DEFAULT 0,
  reservante_id  VARCHAR(64)  NULL,
  CONSTRAINT fk_livros_reservante
    FOREIGN KEY (reservante_id) REFERENCES membros (id)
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
