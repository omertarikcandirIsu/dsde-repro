function D = pdist2(X, Y, metric)
if nargin < 3, metric = 'euclidean'; end
% Stand-in for the Statistics Toolbox pdist2: 'euclidean' and 'cosine' only.
switch metric
    case 'euclidean'
        D = zeros(size(X,1), size(Y,1));
        for i = 1:size(X,1)
            D(i,:) = sqrt(sum((Y - X(i,:)).^2, 2))';
        end
    case 'cosine'
        Xn = X ./ sqrt(sum(X.^2, 2));
        Yn = Y ./ sqrt(sum(Y.^2, 2));
        D = 1 - Xn * Yn';
    otherwise
        error('pdist2 stand-in: unsupported metric %s', metric);
end
end
