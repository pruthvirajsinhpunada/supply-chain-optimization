# Optimization Walkthrough — Full Mathematical Documentation

## Problem Statement

A global retailer must allocate a fixed shipping budget across two product lines to **maximize total profit** while satisfying warehouse and budget constraints.

**Objective Function:**

$$\text{Maximize } Z = 5x_1 + 4x_2$$

**Subject to:**

$$6x_1 + 4x_2 \le 24 \quad \text{(Warehouse capacity)}$$
$$x_1 + 2x_2 \le 6 \quad \text{(Budget constraint)}$$
$$-x_1 + x_2 \le 1 \quad \text{(Balance constraint)}$$
$$x_1, x_2 \ge 0$$

---

## (a) Verify Basic Feasible Solution (BFS)

### Standard Form

Add slack variables $x_3, x_4, x_5 \ge 0$:

$$6x_1 + 4x_2 + x_3 = 24$$
$$x_1 + 2x_2 + x_4 = 6$$
$$-x_1 + x_2 + x_5 = 1$$

### Test Initial Point

$\bar{x} = (0, 0, 24, 6, 1)^T$

**Feasibility Check** (substitute into constraints):

| Constraint | Calculation | Result |
|---|---|---|
| $6(0) + 4(0) + 24$ | $= 24$ | ✓ |
| $0 + 2(0) + 6$ | $= 6$ | ✓ |
| $-0 + 0 + 1$ | $= 1$ | ✓ |

### Basis Matrix

Non-zero components: $x_3 = 24$, $x_4 = 6$, $x_5 = 1$

$$B = \begin{pmatrix} 1 & 0 & 0 \\ 0 & 1 & 0 \\ 0 & 0 & 1 \end{pmatrix}$$

$$\det(B) = 1(1 \cdot 1 - 0 \cdot 0) - 0 + 0 = 1 \neq 0$$

**Conclusion:** $\bar{x}$ is a valid BFS. ✓

---

## (b) Check Optimality

### Matrix Inverse

Since $B = I_3$:

$$B^{-1} = I_3 = \begin{pmatrix} 1 & 0 & 0 \\ 0 & 1 & 0 \\ 0 & 0 & 1 \end{pmatrix}$$

### Dual Vector

Cost vector: $c^T = (5, 4, 0, 0, 0)$, Basis costs: $c_B^T = (0, 0, 0)$

$$y^T = c_B^T B^{-1} = (0, 0, 0) \cdot I_3 = (0, 0, 0)$$

### Reduced Costs

$$\bar{c}_1 = c_1 - y^T A^1 = 5 - (0,0,0) \begin{pmatrix} 6 \\ 1 \\ -1 \end{pmatrix} = 5 > 0$$

$$\bar{c}_2 = c_2 - y^T A^2 = 4 - (0,0,0) \begin{pmatrix} 4 \\ 2 \\ 1 \end{pmatrix} = 4 > 0$$

**Conclusion:** $\bar{c}_1 > 0$ and $\bar{c}_2 > 0$ → **NOT optimal.** Proceed with Simplex iterations.

---

## (c) Simplex Iteration 1

### Entering Variable

$x_1$ has the highest positive reduced cost ($\bar{c}_1 = 5$).

### Direction Vector

$$d_B = -B^{-1} A^1 = -I_3 \begin{pmatrix} 6 \\ 1 \\ -1 \end{pmatrix} = \begin{pmatrix} -6 \\ -1 \\ 1 \end{pmatrix}$$

### Ratio Test

| Variable | Ratio | Eligible? |
|---|---|---|
| $x_3$: | $\frac{-24}{-6} = 4$ | ✓ ← minimum |
| $x_4$: | $\frac{-6}{-1} = 6$ | ✓ |
| $x_5$: | $d_B = 1 > 0$ | Skip (positive) |

**Step length:** $\theta = 4$. **Leaving variable:** $x_3$.

### New Point

$$x^{(1)} = \bar{x} + 4d = \begin{pmatrix} 0\\0\\24\\6\\1 \end{pmatrix} + 4 \begin{pmatrix} 1\\0\\-6\\-1\\1 \end{pmatrix} = \begin{pmatrix} 4\\0\\0\\2\\5 \end{pmatrix}$$

$Z = 5(4) + 4(0) = 20$

---

## (d) Simplex Iteration 2

### New Basis

Basis variables: $\{x_1, x_4, x_5\}$

$$B = \begin{pmatrix} 6 & 0 & 0 \\ 1 & 1 & 0 \\ -1 & 0 & 1 \end{pmatrix}$$

**Verify BFS:** $6(4)=24$ ✓, $1(4)+2=6$ ✓, $-1(4)+5=1$ ✓

$$\det(B) = 6(1 \cdot 1 - 0) = 6 \neq 0 \quad ✓$$

### Matrix Inverse

$$B^{-1} = \frac{1}{6} \begin{pmatrix} 1 & 0 & 0 \\ -1 & 6 & 0 \\ 1 & 0 & 6 \end{pmatrix} = \begin{pmatrix} 1/6 & 0 & 0 \\ -1/6 & 1 & 0 \\ 1/6 & 0 & 1 \end{pmatrix}$$

### Dual Vector

$c_B^T = (5, 0, 0)$

$$y^T = (5, 0, 0) \begin{pmatrix} 1/6 & 0 & 0 \\ -1/6 & 1 & 0 \\ 1/6 & 0 & 1 \end{pmatrix} = (5/6, 0, 0)$$

### Reduced Costs

$$\bar{c}_2 = 4 - (5/6, 0, 0) \begin{pmatrix} 4\\2\\1 \end{pmatrix} = 4 - 20/6 = 4/6 = 2/3 > 0$$

**Entering variable:** $x_2$

### Direction Vector

$$d_B = -B^{-1} A^2 = -\begin{pmatrix} 1/6&0&0\\-1/6&1&0\\1/6&0&1 \end{pmatrix} \begin{pmatrix} 4\\2\\1 \end{pmatrix} = \begin{pmatrix} -2/3\\-4/3\\-5/3 \end{pmatrix}$$

### Ratio Test

| Variable | Ratio |
|---|---|
| $x_1$: | $\frac{-4}{-2/3} = 6$ |
| $x_4$: | $\frac{-2}{-4/3} = 1.5$ ← minimum |

$\theta = 1.5$. **Leaving variable:** $x_4$.

### New Point

$$x^{(2)} = \begin{pmatrix} 4\\0\\0\\2\\5 \end{pmatrix} + 1.5 \begin{pmatrix} -2/3\\1\\0\\-4/3\\-5/3 \end{pmatrix} = \begin{pmatrix} 3\\1.5\\0\\0\\2.5 \end{pmatrix}$$

---

## (e) Optimality Check at $x^{(2)}$

New basis: $\{x_1, x_2, x_5\}$

After computing reduced costs for non-basic variables $x_3, x_4$:

$$\bar{c}_3 \le 0, \quad \bar{c}_4 \le 0$$

**All reduced costs ≤ 0 → OPTIMAL SOLUTION FOUND!**

---

## Final Solution

| Metric | Value |
|---|---|
| **$x_1^*$** (Product Line A) | **3.0 units** |
| **$x_2^*$** (Product Line B) | **1.5 units** |
| **$Z^*$** (Maximum Profit) | **$21.00** |
| **Iterations** | **2** |

### Verification

$$Z = 5(3) + 4(1.5) = 15 + 6 = 21 \quad ✓$$

| Constraint | Check |
|---|---|
| $6(3) + 4(1.5) = 24 \le 24$ | ✓ (binding) |
| $3 + 2(1.5) = 6 \le 6$ | ✓ (binding) |
| $-3 + 1.5 = -1.5 \le 1$ | ✓ (slack = 2.5) |

### Cross-Validation vs scipy

```python
from scipy.optimize import linprog
res = linprog(c=[-5, -4], A_ub=[[6,4],[1,2],[-1,1]], b_ub=[24,6,1])
print(f"scipy: x={res.x}, Z={-res.fun}")
# Output: x=[3.0, 1.5], Z=21.0 ✓
```
