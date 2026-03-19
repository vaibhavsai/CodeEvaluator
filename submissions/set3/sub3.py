# LIS - O(n^2) DP
def compute_lis(seq):
    if not seq:
        return 0
    n = len(seq)
    dp = [1] * n
    for i in range(1, n):
        for j in range(i):
            if seq[j] < seq[i]:
                dp[i] = max(dp[i], dp[j] + 1)
    return max(dp)

n = int(input())
seq = list(map(int, input().split()))
print(compute_lis(seq))
