# Makes mouse_brain_visium.rds: one section of the 10x Visium mouse brain, without its picture. Run inside app/CerebroNexus/default.nix:
# DATA=<CerebroNexus-data> Rscript make_mouse_brain.R <output folder>
suppressMessages({library(SingleCellExperiment); library(Matrix)})
D <- file.path(Sys.getenv("DATA"),"visium-mouse_brain")
x <- readRDS(file.path(D,"builder-v1/visium_mouse_brain_sce.rds"))
x <- x[, x$section == "Anterior_1"]
lc <- logcounts(x); m <- Matrix::rowMeans(lc); v <- Matrix::rowMeans(lc^2) - m^2
want <- intersect(c("Penk","Calb2","Ttr","Cck","Pcp4","Mbp","Rgs9","Neurod6","Ppp1r1b","Slc17a7","Gad1","Plp1","Doc2g"), rownames(x))
keep <- union(want, names(sort(v, decreasing=TRUE))[1:3000]); x <- x[keep,]
metadata(x) <- list(); x$cluster <- factor(x$cluster, levels=paste0("C",1:22)); x$cluster <- droplevels(x$cluster)
colnames(x) <- sub("^Anterior_1_","",colnames(x)); x$sample <- "Anterior"; x$library_id <- NULL; x$region <- NULL; x$orig.ident <- NULL
print(x); print(want); print(apply(reducedDim(x,"spatial"),2,range))
saveRDS(x, file.path(commandArgs(TRUE)[1],"mouse_brain_visium.rds"))
