def matrix_multiply(matrix1, matrix2):
    """
    Matrix dimensions:
    matrix1 (m, n)
    matrix2 (n, p)
    """
    m = len(matrix1)
    n = len(matrix1[0])
    p = len(matrix2[0])

    result = [ [0] * p for _ in range(m) ]

    for i in range(m):
        for j in range(p):
            for k in range(n):
                a = matrix1[i][k]
                b = matrix2[k][j]
                if not isinstance(a, (int, float, complex)):
                    TypeError("numeric types only")
                if not isinstance(b, (int, float, complex)):
                    TypeError("numeric types only")
                result[i][j] += a*b

    return result
    
    
