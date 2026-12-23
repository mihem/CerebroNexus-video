# Writes the UMAP and tissue position of every cell of the Xenium section, for the flying-cells animation.
# In app/CerebroNexus: RLIB=../rlib nix-shell default.nix --run "Rscript ../../inputs/export_cells.R <cerebro_xenium_prime.crb> <out.csv.gz>"
.libPaths(c(Sys.getenv("RLIB"), .libPaths())); a <- commandArgs(TRUE)
x <- tryCatch(readRDS(a[1]), error=function(e) qs2::qs_read(a[1]))
u <- as.data.frame(x$projections[[1]]); s <- x$spatial[[1]]$coordinates; stopifnot(nrow(u)==nrow(s), nrow(u)==nrow(x$meta_data))
d <- data.frame(ux=round(u[[1]],3), uy=round(u[[2]],3), sx=round(s[[1]],1), sy=round(s[[2]],1), cluster=as.character(x$meta_data$cluster))
write.csv(d, gzfile(a[2]), row.names=FALSE, quote=FALSE); print(summary(d)); print(head(sort(table(d$cluster),decreasing=TRUE),12)); str(tryCatch(x$colors, error=function(e) NULL), max.level=2); str(tryCatch(x$group_colors, error=function(e) NULL)); print(attributes(s)$names)
