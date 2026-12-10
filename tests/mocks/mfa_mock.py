import unittest
from dataclasses import dataclass
from collections import namedtuple
import numpy as np

@dataclass
class Vector:
    a: float
    b: float
    c: float

    def __post_init__(self):
        self.norm_squared = self.a ** 2 + self.b ** 2 + self.c ** 2

@dataclass
class Matrix:
    a: float
    b: float
    c: float
    d: float

    def __post_init__(self):
        self.det = self.a * self.d - self.b * self.c

def get_vectors(a=0, b=0, c=0, num_vectors=10):
    return [Vector(a, b, c) for _ in range(num_vectors)]

def get_matrices(a, b, c, d, num_matrices=10):
    return [Matrix(a, b, c, d) for _ in range(num_matrices)]

def get_matrix_from_vectors(v1, v2, v3):
    return Matrix(v1.a + v2.a + v3.a, v1.b + v2.b + v3.b, v1.c + v2.c + v3.c, v1.d + v2.d + v3.d)

def get_vector_from_matrix(m):
    return Vector(m.a, m.b, m.c)

def get_random_matrix(a_max=10, b_max=10, c_max=10, d_max=10, num_matrices=10):
    a = np.random.randint(a_max) / 10
    b = np.random.randint(b_max) / 10
    c = np.random.randint(c_max) / 10
    d = np.random.randint(d_max) / 10
    return Matrix(a, b, c, d)

def get_random_vectors(a_max=10, b_max=10, c_max=10, num_vectors=10):
    a = np.random.randint(a_max) / 10
    b = np.random.randint(b_max) / 10
    c = np.random.randint(c_max) / 10
    return Vector(a, b, c)
