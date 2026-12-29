-- Имена и номера из dump/myDb.sql исходного проекта.
CREATE TABLE Person (
  id INT NOT NULL PRIMARY KEY,
  name VARCHAR(20) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO Person (id, name) VALUES
  (1, 'William'),
  (2, 'Marc'),
  (3, 'John');
