// Units: mm. Base (z=0) faces inside of enclosure roof.
// Replacement guide at x=0; clip fits adjacent intact guide at x=15.25.
$fn=120;
fit=11.50;
height=16.8;
spacing=15.25;
module repair(){
 difference(){
  union(){
   cylinder(h=height,d=11.5);
   cylinder(h=2.0,d=14.4);
   translate([spacing,0,0]) cylinder(h=5,d=fit+3.2);
   translate([0,-2.5,0]) cube([spacing,5,5]);
  }
  translate([0,0,-0.1]) cylinder(h=height+0.2,d=8.5);
  translate([0,0,-0.1]) cylinder(h=1.3,d=11.9);
  translate([spacing,0,-0.1]) cylinder(h=5.2,d=fit);
  // Small opening permits modest flex; do not force onto original guide.
  translate([spacing,-0.6,-0.1]) cube([10,1.2,5.2]);
 }
}
repair();
