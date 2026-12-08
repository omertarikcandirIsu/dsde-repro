function y = randsample(n, k)
% Stand-in for the Statistics Toolbox randsample(n,k) without replacement.
y = randperm(n, k)';
end
